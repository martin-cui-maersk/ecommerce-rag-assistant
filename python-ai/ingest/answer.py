import argparse
from ai_client import chat_with_llm

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", required=True)
    args = parser.parse_args()

    resp = chat_with_llm(args.query)
    print(resp)

if __name__ == "__main__":
    main()