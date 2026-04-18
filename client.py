import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_URL = "http://127.0.0.1:8000/api/submissions"


def build_payload() -> dict[str, str]:
    print("Send a new request to the web app API")
    return {
        "name": input("Name: ").strip(),
        "email": input("Email: ").strip(),
        "topic": input("Topic [general/bug/feature/support/other]: ").strip().lower() or "general",
        "priority": input("Priority [low/medium/high]: ").strip().lower() or "medium",
        "message": input("Message: ").strip(),
    }


def post_submission(payload: dict[str, str]) -> None:
    request = Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urlopen(request, timeout=10) as response:
        data = response.read().decode("utf-8")
        print("\nResponse:")
        print(json.dumps(json.loads(data), indent=2, ensure_ascii=False))


def main() -> None:
    payload = build_payload()
    try:
        post_submission(payload)
    except HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        print(f"\nHTTP error {err.code}: {body}")
    except URLError as err:
        print(f"\nConnection failed: {err.reason}")
        print("Start the server first with: python server.py")


if __name__ == "__main__":
    main()
