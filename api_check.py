import os
import sys
import anthropic
from dotenv import load_dotenv

load_dotenv()


def check_api_key() -> bool:
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        print("FAIL  ANTHROPIC_API_KEY is not set")
        return False
    print(f"OK    ANTHROPIC_API_KEY found ({key[:8]}...)")
    return True


def check_connection() -> bool:
    try:
        client = anthropic.Anthropic()
        models = client.models.list()
        ids = [m.id for m in models.data[:3]]
        print(f"OK    API reachable — models: {', '.join(ids)}")
        return True
    except anthropic.AuthenticationError:
        print("FAIL  Authentication error — check your API key")
    except anthropic.APIConnectionError as e:
        print(f"FAIL  Connection error: {e}")
    except Exception as e:
        print(f"FAIL  Unexpected error: {e}")
    return False


def check_inference() -> bool:
    try:
        client = anthropic.Anthropic()
        response = client.messages.create(
            model="claude-opus-4-8",
            max_tokens=64,
            messages=[{"role": "user", "content": "Reply with the single word: pong"}],
        )
        text = response.content[0].text.strip()
        print(f"OK    Inference working — response: {text!r}")
        return True
    except Exception as e:
        print(f"FAIL  Inference error: {e}")
        return False


def main():
    print("Anthropic API check\n" + "-" * 40)
    results = [
        check_api_key(),
        check_connection(),
        check_inference(),
    ]
    print("-" * 40)
    if all(results):
        print("All checks passed.")
    else:
        print(f"{results.count(False)} check(s) failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
