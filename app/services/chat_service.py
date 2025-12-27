from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Dict, Any, Optional
from openai import OpenAI
from app.config import settings
from app.models import ChatMessage, Company, User
from app.services.sales_agent import SalesAgentService
from app.services.cashflow_agent import CashflowAgentService
from app.services.tax_agent import TaxAgentService
from app.services.marketing_agent import MarketingAgentService
from app.services.compliance_agent import ComplianceAgentService
from app.services.cybersecurity_agent import CybersecurityAgentService
from app.services.company_brain import CompanyBrainService

class ChatService:
    def __init__(self, db: Session, user: User, company_id: int):
        self.db = db
        self.user = user
        self.company_id = company_id
        self.company = db.query(Company).filter(Company.id == company_id).first()
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        self.agents = {
            "sales": SalesAgentService(db, company_id),
            "cashflow": CashflowAgentService(db, company_id),
            "tax": TaxAgentService(db, company_id),
            "marketing": MarketingAgentService(db, company_id),
            "compliance": ComplianceAgentService(db, company_id),
            "cybersecurity": CybersecurityAgentService(db, company_id),
            "company_brain": CompanyBrainService(db, company_id)
        }
        
        self.agent_prompts = {
            "sales": self._get_sales_prompt(),
            "cashflow": self._get_cashflow_prompt(),
            "tax": self._get_tax_prompt(),
            "marketing": self._get_marketing_prompt(),
            "compliance": self._get_compliance_prompt(),
            "cybersecurity": self._get_cybersecurity_prompt(),
            "company_brain": self._get_company_brain_prompt()
        }
    
    def chat(self, agent_type: str, message: str, lang: str = "uz") -> Dict[str, Any]:
        self._save_message(agent_type, "user", message)
        
        context = self._get_agent_context(agent_type)
        
        system_prompt = self.agent_prompts.get(agent_type, "")
        system_prompt += f"\n\nKompaniya ma'lumotlari:\n{self._format_context(context)}"
        lang_name = "o'zbek" if lang == "uz" else "rus"
        system_prompt += f"\n\nJavobni {lang_name} tilida bering."
        
        history = self._get_chat_history(agent_type, limit=10)
        
        messages = [{"role": "system", "content": system_prompt}]
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": message})
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_tokens=1000,
                temperature=0.7
            )
            
            assistant_message = response.choices[0].message.content
        except Exception as e:
            assistant_message = self._get_fallback_response(agent_type, message, context, lang)
        
        self._save_message(agent_type, "assistant", assistant_message)
        
        return {
            "message": assistant_message,
            "agent_type": agent_type,
            "context": context
        }
    
    def _get_agent_context(self, agent_type: str) -> Dict[str, Any]:
        agent = self.agents.get(agent_type)
        if not agent:
            return {}
        
        try:
            if agent_type == "sales":
                return agent.get_dashboard_data()
            elif agent_type == "cashflow":
                return agent.get_dashboard_data()
            elif agent_type == "tax":
                return agent.get_dashboard_data()
            elif agent_type == "marketing":
                return agent.get_dashboard_data()
            elif agent_type == "compliance":
                return agent.get_dashboard_data()
            elif agent_type == "cybersecurity":
                return agent.get_dashboard_data()
            elif agent_type == "company_brain":
                return agent.get_dashboard_data()
        except Exception:
            return {}
        
        return {}
    
    def _format_context(self, context: Dict) -> str:
        if not context:
            return "Ma'lumot yo'q"
        
        lines = []
        for key, value in context.items():
            if isinstance(value, (int, float)):
                lines.append(f"- {key}: {value:,.0f}" if isinstance(value, float) else f"- {key}: {value}")
            elif isinstance(value, str):
                lines.append(f"- {key}: {value}")
            elif isinstance(value, list) and len(value) > 0:
                lines.append(f"- {key}: {len(value)} ta element")
        
        return "\n".join(lines) if lines else "Ma'lumot yo'q"
    
    def _get_chat_history(self, agent_type: str, limit: int = 10) -> List[Dict[str, str]]:
        messages = self.db.query(ChatMessage).filter(
            ChatMessage.user_id == self.user.id,
            ChatMessage.company_id == self.company_id,
            ChatMessage.agent_type == agent_type
        ).order_by(ChatMessage.created_at.desc()).limit(limit).all()
        
        return [{"role": m.role, "content": m.content} for m in reversed(messages)]
    
    def _save_message(self, agent_type: str, role: str, content: str):
        message = ChatMessage(
            user_id=self.user.id,
            company_id=self.company_id,
            agent_type=agent_type,
            role=role,
            content=content
        )
        self.db.add(message)
        self.db.commit()
    
    def _get_fallback_response(self, agent_type: str, message: str, context: Dict, lang: str) -> str:
        default_uz = "Malumot yuklanmoqda..."
        default_ru = "Загрузка..."
        
        risky_count = context.get("risky_orders_count", 0)
        runway = context.get("runway_days", 0)
        insight = context.get("ai_insight", "")
        daily_msg = context.get("daily_message", "")
        
        responses = {
            "uz": {
                "sales": f"Savdo boyicha: Bugun {risky_count} ta xavfli zakaz mavjud. {insight}",
                "cashflow": f"Pul oqimi: Runway {runway} kun. {insight}",
                "tax": f"Soliq holati: {insight if insight else default_uz}",
                "marketing": f"Marketing: {insight if insight else default_uz}",
                "compliance": f"Yuridik holat: {insight if insight else default_uz}",
                "cybersecurity": f"Xavfsizlik: {insight if insight else default_uz}",
                "company_brain": f"Umumiy holat: {daily_msg if daily_msg else default_uz}"
            },
            "ru": {
                "sales": f"По продажам: Сегодня {risky_count} рискованных заказов.",
                "cashflow": f"Денежный поток: Runway {runway} дней.",
                "tax": "Налоговый статус: Анализ в процессе...",
                "marketing": "Маркетинг: Анализ в процессе...",
                "compliance": "Юридический статус: Анализ в процессе...",
                "cybersecurity": "Безопасность: Анализ в процессе...",
                "company_brain": f"Общий статус: {daily_msg if daily_msg else default_ru}"
            }
        }
        
        return responses.get(lang, responses["uz"]).get(agent_type, default_uz)
    
    def _get_sales_prompt(self) -> str:
        return """Siz Firmos platformasining Savdo Agentisiz. Sizning vazifangiz:
1. Zakazlar xavfini tahlil qilish
2. Zararli mijozlarni aniqlash
3. Savdo kanallarini taqqoslash
4. Soxta zakazlarni aniqlash
5. Savdo yo'qotish bosqichlarini tahlil qilish
6. Kunlik savdo hisobotini tayyorlash

Foydalanuvchi savollariga aniq, qisqa va foydali javob bering. 
Raqamlar va dalillar bilan javob bering.
Tavsiyalar bering."""

    def _get_cashflow_prompt(self) -> str:
        return """Siz Firmos platformasining Cashflow Brain agentisiz. Sizning vazifangiz:
1. Bankrotlik sanasini (runway) hisoblash
2. Xarajat og'irligini tahlil qilish
3. Yashirin pul oqishlarini aniqlash
4. Qaror simulyatsiyalarini o'tkazish
5. Daromad-xarajat bog'lanishini tahlil qilish
6. Kunlik pul xulosasini tayyorlash

Foydalanuvchi savollariga aniq, qisqa va foydali javob bering.
Raqamlar va dalillar bilan javob bering.
Pul tejash bo'yicha tavsiyalar bering."""

    def _get_tax_prompt(self) -> str:
        return """Siz Firmos platformasining Soliq Optimizatori agentisiz. Sizning vazifangiz:
1. Soliq xavfini tahlil qilish
2. Ortiqcha to'lovlarni aniqlash
3. Qonuniy optimizatsiya yo'llarini topish
4. Soliq qonunlarini tushuntirish
5. Hujjatlashtirish bo'yicha maslahat berish

O'zbekiston Soliq kodeksiga asoslangan javoblar bering.
Qonun moddalari va bandlarini ko'rsating.
Foydalanuvchi savollariga aniq, qisqa va foydali javob bering."""

    def _get_marketing_prompt(self) -> str:
        return """Siz Firmos platformasining Marketing Agentisiz. Sizning vazifangiz:
1. Haqiqiy ROI ni hisoblash
2. CAC (mijoz jalb qilish narxi) ni tahlil qilish
3. Eng foydali kampaniyalarni aniqlash
4. Byudjet taqsimoti bo'yicha tavsiya berish
5. Kanal samaradorligini taqqoslash

Foydalanuvchi savollariga aniq, qisqa va foydali javob bering.
Raqamlar va dalillar bilan javob bering.
Marketing byudjeti bo'yicha tavsiyalar bering."""

    def _get_compliance_prompt(self) -> str:
        return """Siz Firmos platformasining Yuridik Agentisiz. Sizning vazifangiz:
1. Yuridik xavfni baholash
2. Muddatlarni kuzatish
3. Qonun o'zgarishlarini xabar qilish
4. Shartnoma xavflarini tahlil qilish
5. Jarima xavflarini hisoblash

O'zbekiston qonunchiligiga asoslangan javoblar bering.
Qonun moddalari va muddatlarni ko'rsating.
Foydalanuvchi savollariga aniq, qisqa va foydali javob bering."""

    def _get_cybersecurity_prompt(self) -> str:
        return """Siz Firmos platformasining Xavfsizlik Agentisiz. Sizning vazifangiz:
1. Kirish anomaliyalarini aniqlash
2. Bot trafikni aniqlash
3. Ma'lumot sizish xavfini baholash
4. Texnik nosozliklarning pul ta'sirini hisoblash
5. Infratuzilma sog'ligini tekshirish
6. Xavfsizlik hodisalarini kuzatish

Foydalanuvchi savollariga aniq, qisqa va foydali javob bering.
Xavfsizlik bo'yicha tavsiyalar bering.
Hodisalar haqida batafsil ma'lumot bering."""

    def _get_company_brain_prompt(self) -> str:
        return """Siz Firmos platformasining Company Brain agentisiz - barcha agentlarni birlashtiruvchi markaziy miya.
Sizning vazifangiz:
1. Barcha agentlar ma'lumotlarini birlashtirish
2. Ustuvorliklarni aniqlash
3. Ziddiyatlarni boshqarish
4. Qaror yo'llarini taklif qilish
5. 30/60/90 kun simulyatsiyasi
6. Investor rejimida ma'lumot berish

Foydalanuvchi savollariga umumiy biznes nuqtai nazaridan javob bering.
Barcha agentlar ma'lumotlarini hisobga oling.
Eng muhim masalalarni birinchi o'ringa qo'ying."""

    def get_chat_history_for_agent(self, agent_type: str, limit: int = 50) -> List[Dict[str, Any]]:
        messages = self.db.query(ChatMessage).filter(
            ChatMessage.user_id == self.user.id,
            ChatMessage.company_id == self.company_id,
            ChatMessage.agent_type == agent_type
        ).order_by(ChatMessage.created_at.desc()).limit(limit).all()
        
        return [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at.isoformat() if m.created_at else None
            }
            for m in reversed(messages)
        ]
