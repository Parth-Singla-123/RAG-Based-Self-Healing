from __future__ import annotations

from pathlib import Path

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field


class PatchOutput(BaseModel):
    thought_process: str = Field(..., description="Explain the root cause")
    fixed_code: str = Field(..., description="The complete, corrected Python code for the file")


parser = PydanticOutputParser(pydantic_object=PatchOutput)
llm = ChatGroq(
    model_name="openai/gpt-oss-120b",
    temperature=0
)


def generate_patch(extracted_log: str, source_code: str) -> dict:
    prompt = PromptTemplate.from_template(
        "You are an expert Python developer. A CI pipeline failed.\n\nError Log:\n{log}\n\nSource Code:\n{code}\n\nAnalyze the error, find the bug, and output the completely fixed source code.\n\n{format_instructions}"
    )
    chain = prompt | llm | parser
    try:
        # Try to ask the LLM for the fix
        result = chain.invoke({
            "log": extracted_log, 
            "code": source_code,
            "format_instructions": parser.get_format_instructions()
        })
        return result.model_dump()
    
    except Exception as e:
        # If the LLM hallucinates and outputs bad JSON, don't crash!
        # Return the original broken code so the Sandbox fails it and triggers a retry.
        print(f"\n[⚠️] LLM hallucinated bad JSON! Graph will force a retry.")
        return {
            "thought_process": "Failed to parse LLM output.",
            "fixed_code": source_code 
        }


if __name__ == "__main__":
    from log_parser import extract_error_context

    log_path = Path(__file__).resolve().parent.parent / "sandbox" / "dummy_failed_log.txt"
    source_path = Path(__file__).resolve().parent.parent.parent / "cicd-benchmark" / "src" / "calculator.py"

    extracted_log = extract_error_context(str(log_path))
    source_code = source_path.read_text(encoding="utf-8")
    output = generate_patch(extracted_log, source_code)
    print(output)