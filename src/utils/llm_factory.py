"""LLM factory for creating LLMs from different providers (OpenAI, Ollama)."""

import os
from typing import Optional

# LangChain imports - latest version
from langchain_openai import ChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel


def create_llm(
    provider: str = "openai",
    model: str = "gpt-4",
    temperature: float = 0.0,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None
) -> BaseChatModel:
    """
    Create LLM from specified provider.
    
    Args:
        provider: "openai" or "ollama"
        model: Model name (e.g., "gpt-4", "llama2", "mistral")
        temperature: Temperature for generation
        base_url: Base URL for API (for Ollama, typically "http://localhost:11434")
        api_key: API key (for OpenAI)
        
    Returns:
        LangChain LLM/ChatModel instance
    """
    if provider.lower() == "openai":
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key
        )
    elif provider.lower() == "ollama":
        # Try to use langchain-ollama first (newer), fallback to langchain_community
        try:
            from langchain_ollama import ChatOllama
        except ImportError:
            from langchain_community.chat_models import ChatOllama
        
        base_url = base_url or "http://localhost:11434"
        return ChatOllama(
            model=model,
            temperature=temperature,
            base_url=base_url
        )
    else:
        raise ValueError(f"Unknown provider: {provider}. Use 'openai' or 'ollama'")


def create_llm_from_config(config: dict, llm_type: str = "generation") -> BaseChatModel:
    """
    Create LLM from configuration dictionary.
    
    Args:
        config: Configuration dictionary
        llm_type: "generation", "decomposition", or "attribution"
        
    Returns:
        LangChain LLM/ChatModel instance
    """
    llm_config = config.get("llm", {})
    
    # Determine provider
    provider = llm_config.get("provider", "openai")
    
    # Determine model based on type
    if llm_type == "generation":
        model = llm_config.get("generation_model", "gpt-4")
    elif llm_type == "decomposition":
        model = llm_config.get("decomposition_model", "gpt-4")
    elif llm_type == "attribution":
        model = llm_config.get("attribution_model", llm_config.get("generation_model", "gpt-4"))
    else:
        model = llm_config.get("generation_model", "gpt-4")
    
    temperature = llm_config.get("temperature", 0.0)
    
    # Ollama-specific config
    ollama_config = config.get("ollama", {})
    base_url = ollama_config.get("base_url", "http://localhost:11434")
    
    # OpenAI API key - check config first, then environment variable
    api_key = llm_config.get("api_key")
    if not api_key and provider.lower() == "openai":
        api_key = os.environ.get("OPENAI_API_KEY")
    
    return create_llm(
        provider=provider,
        model=model,
        temperature=temperature,
        base_url=base_url,
        api_key=api_key
    )

