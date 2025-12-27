from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.database import get_db
from app.models import User, Order, Customer
from app.schemas.order import OrderCreate, OrderResponse, OrderRiskResponse
from app.utils.auth import get_current_user
from app.services.sales_agent import SalesAgentService

router = APIRouter(prefix="/orders", tags=["orders"])

@router.post("/", response_model=OrderResponse)
async def create_order(
    order_data: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    customer = None
    if order_data.customer_id:
        customer = db.query(Customer).filter(
            Customer.id == order_data.customer_id,
            Customer.company_id == current_user.company_id
        ).first()
    elif order_data.customer_name or order_data.customer_phone:
        customer = Customer(
            company_id=current_user.company_id,
            name=order_data.customer_name,
            phone=order_data.customer_phone
        )
        db.add(customer)
        db.commit()
        db.refresh(customer)
    
    order = Order(
        company_id=current_user.company_id,
        customer_id=customer.id if customer else None,
        order_amount=order_data.order_amount,
        prepayment_amount=order_data.prepayment_amount,
        order_source=order_data.order_source,
        cost=order_data.cost,
        revenue=order_data.order_amount,
        ip_address=order_data.ip_address,
        order_time=datetime.utcnow()
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    
    sales_service = SalesAgentService(db, current_user.company_id)
    sales_service.calculate_order_risk(order)
    
    if customer:
        customer.total_orders += 1
        customer.total_revenue += order.revenue or order.order_amount
        customer.total_cost += order.cost or 0
        if customer.total_orders > 0:
            customer.avg_profit_per_order = (customer.total_revenue - customer.total_cost) / customer.total_orders
        db.commit()
    
    return order

@router.get("/", response_model=List[OrderResponse])
async def get_orders(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    orders = db.query(Order).filter(
        Order.company_id == current_user.company_id
    ).order_by(Order.created_at.desc()).offset(skip).limit(limit).all()
    
    return orders

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.company_id == current_user.company_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return order

@router.get("/{order_id}/risk", response_model=OrderRiskResponse)
async def get_order_risk(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.company_id == current_user.company_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    sales_service = SalesAgentService(db, current_user.company_id)
    risk_data = sales_service.calculate_order_risk(order)
    
    return OrderRiskResponse(
        order_id=risk_data["order_id"],
        risk_score=risk_data["risk_score"],
        risk_level=risk_data["risk_level"],
        reasons=risk_data["reasons"],
        recommendation=risk_data["recommendation"],
        generated_at=risk_data["generated_at"]
    )

@router.put("/{order_id}/status")
async def update_order_status(
    order_id: int,
    status: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.company_id == current_user.company_id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    valid_statuses = ["pending", "confirmed", "completed", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    old_status = order.status
    order.status = status
    
    if order.customer_id:
        customer = db.query(Customer).filter(Customer.id == order.customer_id).first()
        if customer:
            if status == "completed" and old_status != "completed":
                customer.completed_orders += 1
            elif status == "cancelled" and old_status != "cancelled":
                customer.cancelled_orders += 1
            
            if customer.total_orders > 0:
                customer.cancel_rate = customer.cancelled_orders / customer.total_orders
    
    db.commit()
    
    return {"message": "Status updated", "status": status}
