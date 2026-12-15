
import os
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

from src.utils.config_loader import load_config

load_dotenv()


def load_llm(provider=None):

    config = load_config()
    llm_config = config["llm"]

    if provider is None:
        provider = llm_config["provider"]

    provider = provider.lower()

    if provider == "openai":

        return ChatOpenAI(
            model=llm_config["model_openai"],
            temperature=llm_config.get("temperature", 0),
            max_tokens=llm_config.get("max_tokens", 1000),
            api_key=os.getenv("OPENAI_API_KEY")
        )

    elif provider == "gemini":

        return ChatGoogleGenerativeAI(
            model=llm_config["model_gemini"],
            temperature=llm_config.get("temperature", 0),
            max_output_tokens=llm_config.get("max_tokens", 1000),
            google_api_key=os.getenv("GEMINI_API_KEY")
        )

    else:
        raise ValueError(
            f"Unsupported provider: {provider}"
        )
