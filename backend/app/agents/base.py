from typing import TypeVar

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.gateway.firewall import scan_untrusted_text
from app.gateway.providers import LLMProvider
from app.gateway.router import invoke_structured_llm
from app.models import Agent, LLMCall, Precedent

SchemaT = TypeVar("SchemaT", bound="AgentOutput")


class AgentOutput(BaseModel):
    reasoning: str = Field(min_length=5)
    confidence: float = Field(ge=0.0, le=1.0)


def find_precedents(db: Session, *, category: str, limit: int = 3) -> list[Precedent]:
    return list(
        db.scalars(
            select(Precedent)
            .where(Precedent.category == category)
            .order_by(Precedent.created_at.desc())
            .limit(limit)
        ).all()
    )


class BaseAgent:
    agent_id: str
    system_prompt: str

    def load_profile(self, db: Session) -> Agent:
        agent = db.get(Agent, self.agent_id)
        if not agent:
            raise ValueError(f"Agent '{self.agent_id}' is not seeded in database.")
        return agent

    def run_structured(
        self,
        db: Session,
        *,
        prompt: str,
        schema: type[SchemaT],
        risk_score: float = 20.0,
        complexity: str = "low",
        run_id: str | None = None,
        custom_providers: list[LLMProvider] | None = None,
    ) -> tuple[SchemaT, LLMCall]:
        firewall = scan_untrusted_text(prompt)
        return invoke_structured_llm(
            db,
            agent_id=self.agent_id,
            prompt=firewall.sanitized_text,
            system_prompt=self.system_prompt,
            schema=schema,
            risk_score=risk_score,
            complexity=complexity,
            run_id=run_id,
            custom_providers=custom_providers,
            backoff_base_s=0.0 if custom_providers else 0.5,
        )
