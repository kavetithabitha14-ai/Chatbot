from __future__ import annotations

from typing import Tuple
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()


class LLMUtils:
    def __init__(self, model: str = "gpt-4o-mini", temperature: float = 0.0):
        self.llm = ChatOpenAI(model=model, temperature=temperature)

        self.validate_prompt = PromptTemplate.from_template(
            """You are a strict mathematics question validator.

A valid question must:
- be about mathematics
- be clearly stated
- include required context
- be solvable without guessing missing info
- not be meta or about cheating

Return EXACTLY:

Line 1: YES or NO  
Line 2: A short explanation.

Question:
{question}
"""
        )

        self.refine_prompt = PromptTemplate.from_template(
            """You rewrite math questions so they are precise and self-contained.

Rules:
- Preserve meaning
- Clarify missing assumptions
- Remove fluff
- Output only the refined question

Previous refinement:
{previous_refinement}

Original question:
{question}

Refined question:
"""
        )

        self.validate_chain = self.validate_prompt | self.llm | StrOutputParser()
        self.refine_chain = self.refine_prompt | self.llm | StrOutputParser()

    def validate_question(self, question: str) -> Tuple[bool, str]:
        result = self.validate_chain.invoke({"question": question})
        lines = [l.strip() for l in result.strip().split("\n") if l.strip()]
        tag = lines[0].upper() if lines else "NO"
        explanation = lines[1] if len(lines) > 1 else ""
        return (tag == "YES", explanation)

    def refine_question(self, question: str, previous_refinement: str = "") -> str:
        refined = self.refine_chain.invoke(
            {"question": question, "previous_refinement": previous_refinement or ""}
        )
        return refined.strip()
