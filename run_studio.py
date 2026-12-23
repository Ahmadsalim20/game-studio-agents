"""تشغيل استوديو الألعاب من الطرفية مع عرض اسم كل وكيل يتكلم.

    .venv\\Scripts\\python.exe run_studio.py
"""

import asyncio
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / "game_studio" / ".env")

from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai import types  # noqa: E402

from game_studio.agent import root_agent  # noqa: E402

APP, USER = "game_studio", "local_user"


async def main() -> None:
    sessions = InMemorySessionService()
    session = await sessions.create_session(app_name=APP, user_id=USER)
    runner = Runner(agent=root_agent, app_name=APP, session_service=sessions)
    print("🎮 استوديو الألعاب جاهز. اكتب طلبك (أو exit للخروج).")

    while True:
        prompt = input("\nأنت: ").strip()
        if prompt.lower() in {"exit", "خروج"}:
            break
        if not prompt:
            continue
        message = types.Content(role="user", parts=[types.Part(text=prompt)])
        async for event in runner.run_async(
            user_id=USER, session_id=session.id, new_message=message
        ):
            if not event.content or not event.content.parts:
                continue
            for part in event.content.parts:
                if part.function_call:
                    print(f"  🔧 [{event.author}] يستخدم {part.function_call.name}")
                elif part.text and not getattr(part, "thought", False):
                    print(f"\n[{event.author}]:\n{part.text}")


if __name__ == "__main__":
    asyncio.run(main())
