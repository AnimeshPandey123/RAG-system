#!/usr/bin/env python3
"""Helper script to switch between OpenAI and Ollama providers in config.yaml"""

import yaml
import sys
import os

def switch_provider(provider: str, model: str = None):
    """Switch the provider in config.yaml"""
    config_path = "config.yaml"
    
    if not os.path.exists(config_path):
        print(f"Error: {config_path} not found")
        return False
    
    # Read config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    if provider not in ['openai', 'ollama']:
        print(f"Error: Provider must be 'openai' or 'ollama', got '{provider}'")
        return False
    
    # Update provider
    config['llm']['provider'] = provider
    
    # Update models if provided
    if model:
        config['llm']['generation_model'] = model
        config['llm']['decomposition_model'] = model
        config['llm']['attribution_model'] = model
        config['llm']['fallback_model'] = model
    else:
        # Set default models based on provider
        if provider == 'openai':
            config['llm']['generation_model'] = 'gpt-3.5-turbo'
            config['llm']['decomposition_model'] = 'gpt-3.5-turbo'
            config['llm']['attribution_model'] = 'gpt-3.5-turbo'
            config['llm']['fallback_model'] = 'gpt-3.5-turbo'
        else:  # ollama
            config['llm']['generation_model'] = 'gemma3:latest'
            config['llm']['decomposition_model'] = 'gemma3:latest'
            config['llm']['attribution_model'] = 'gemma3:latest'
            config['llm']['fallback_model'] = 'gemma3:latest'
    
    # Update embeddings if needed
    if provider == 'openai':
        config['embeddings']['provider'] = 'openai'
        config['embeddings']['model'] = 'text-embedding-3-small'
    else:
        config['embeddings']['provider'] = 'sentence-transformers'
        config['embeddings']['model'] = 'all-MiniLM-L6-v2'
    
    # Write config
    with open(config_path, 'w') as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
    
    print(f"✓ Switched to {provider.upper()}")
    print(f"  Generation model: {config['llm']['generation_model']}")
    print(f"  Embedding provider: {config['embeddings']['provider']}")
    
    if provider == 'openai':
        if not os.environ.get('OPENAI_API_KEY'):
            print("⚠ Warning: OPENAI_API_KEY not set in environment")
            print("   Make sure to set it in .env file or export it")
    else:
        print("  Make sure Ollama server is running: ollama serve")
    
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python switch_provider.py <openai|ollama> [model_name]")
        print("\nExamples:")
        print("  python switch_provider.py openai")
        print("  python switch_provider.py openai gpt-4")
        print("  python switch_provider.py ollama")
        print("  python switch_provider.py ollama llama2")
        sys.exit(1)
    
    provider = sys.argv[1].lower()
    model = sys.argv[2] if len(sys.argv) > 2 else None
    
    switch_provider(provider, model)


