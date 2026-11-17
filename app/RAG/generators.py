# ===== STEP 6: GENERATION =====
# Write the answer from the question and the numbered context, with OpenAI or Ollama.
from __future__ import annotations

import ollama
from langchain_core.language_models import BaseChatModel  # App: type shared by ChatOpenAI and ChatOllama
from langchain_core.output_parsers import StrOutputParser  # Step 6
from langchain_core.prompts import ChatPromptTemplate  # Step 6
from langchain_ollama import ChatOllama  # Step 6
from langchain_openai import ChatOpenAI  # App: OpenAI provider

from RAG.config import RAG_config
from RAG.providers import get_openai_client
from RAG.ragTypes import Generator

# App: the assistant answers from the bank policies, not the annual report
SYSTEM_PROMPT = (
    "You are a complaint policy assistant for bank complaint analysts. "
    "Answer only from the numbered context. Cite sources like [1]. "
    "If the context does not contain the answer, say you cannot find it in the policies."
)
USER_PROMPT = "Context:\n{context}\n\nQuestion: {question}"


class PyGenerator(Generator):
    """Python version: send the prompt to Ollama directly."""

    name = "ollama"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg

    def generate(self, query: str, context: str) -> str:
        """Ask the LLM to answer from the context only."""
        user_message = USER_PROMPT.format(context=context, question=query)
        # App: OpenAI. No temperature: reasoning models such as gpt-6-luna may refuse it
        if self.cfg.provider == "openai":
            openai_response = get_openai_client().chat.completions.create(
                model=self.cfg.llm_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                reasoning_effort=self.cfg.reasoning_effort,
            )
            return openai_response.choices[0].message.content or ""

        response = ollama.chat(
            model=self.cfg.llm_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            options={"temperature": 0},
        )
        return response.message.content or ""


class LCGenerator(Generator):
    """LangChain version: a prompt, a model and a parser joined into one chain."""

    name = "lcel"

    def __init__(self, cfg: RAG_config) -> None:
        prompt = ChatPromptTemplate.from_messages(
            [("system", SYSTEM_PROMPT), ("human", USER_PROMPT)]
        )
        # App: OpenAI or Ollama, the rest of the chain doesn't change
        model: BaseChatModel
        if cfg.provider == "openai":
            model = ChatOpenAI(model=cfg.llm_model, reasoning_effort=cfg.reasoning_effort)
        else:
            model = ChatOllama(model=cfg.llm_model, temperature=0)
        self.chain = prompt | model | StrOutputParser()

    def generate(self, query: str, context: str) -> str:
        """Fill in the prompt, call the model and return its text, in one call."""
        return self.chain.invoke({"context": context, "question": query})
