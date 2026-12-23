from getpass import getpass
from pathlib import Path

from dotenv import set_key

path = Path(__file__).resolve().parents[1] / ".env"

key = getpass("Gemini API key (hidden): ").strip()
model = input(
    "Model ID [gemini-3.5-flash-lite]: "
).strip() or "gemini-3.5-flash-lite"

if not key:
    raise SystemExit("No key entered; configuration unchanged.")

path.touch(mode=0o600, exist_ok=True)
path.chmod(0o600)
set_key(str(path), "GEMINI_API_KEY", key)
set_key(str(path), "GEMINI_MODEL", model)

print("Configuration saved. No Gemini request was made.")
