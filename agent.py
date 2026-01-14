# from dotenv import load_dotenv

# from livekit import agents
# from livekit.agents import AgentSession, Agent, RoomInputOptions
# from livekit.plugins import noise_cancellation, silero
# from livekit.plugins import google 
# from livekit.plugins.google.beta import realtime
# from prompts import AGENT_INSTRUCTION , SESSION_INSTRUCTION

# load_dotenv(".env.local")


# class Assistant(Agent):
#     def __init__(self) -> None:
#         super().__init__(
#             instructions=AGENT_INSTRUCTION,
#             llm = google.beta.realtime.RealtimeModel(
#                 model="models/gemini-2.5-flash-native-audio-latest",
#                 voice = "Aoede",
#                 temperature = 0.8
#             )
#         )

# async def entrypoint(ctx: agents.JobContext):
#     session = AgentSession()
#     await session.start(
#         room = ctx.room,
#         agent = Assistant(),
#         room_input_options = RoomInputOptions(
#             video_enabled = True,
#             noise_cancellation=noise_cancellation.BVC()
#         )
#     )

#     await ctx.connect() 

#     await session.generate_reply(
#         instructions = SESSION_INSTRUCTION
#     )

# if __name__ == "__main__":
#     agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint)) 


# from dotenv import load_dotenv

# from livekit import agents
# from livekit.agents import (
#     Agent,
#     AgentSession,
#     JobContext,
#     RoomInputOptions,
#     WorkerOptions,
# )
# from livekit.plugins import noise_cancellation
# from livekit.plugins.google import realtime

# from prompts import AGENT_INSTRUCTION, SESSION_INSTRUCTION

# load_dotenv(".env.local")


# class Assistant(Agent):
#     def __init__(self):
#         super().__init__(
#             instructions=AGENT_INSTRUCTION,
#             llm=realtime.RealtimeModel(
#                 model="models/gemini-2.5-flash-native-audio-latest",
#                 voice="Aoede",
#                 temperature=0.8,
#             ),
#         )


# async def entrypoint(ctx: JobContext):
#     print("🟢 Job connected, waiting for user...")

#     session = AgentSession()

#     # Start agent session
#     await session.start(
#         room=ctx.room,
#         agent=Assistant(),
#         room_input_options=RoomInputOptions(
#             audio_enabled=True,
#             video_enabled=False,
#             noise_cancellation=noise_cancellation.BVC(),
#         ),
#     )

#     # Connect to room
#     await ctx.connect()

#     user_joined = False

#     @ctx.room.on("participant_connected")
#     async def on_participant_connected(participant):
#         nonlocal user_joined
#         if user_joined:
#             return

#         user_joined = True
#         print(f"👤 User joined: {participant.identity}")

#         # 🔊 Force Gemini to speak
#         await session.generate_reply(
#             instructions=SESSION_INSTRUCTION
#         )


# if __name__ == "__main__":
#     agents.cli.run_app(
#         WorkerOptions(
#             entrypoint_fnc=entrypoint,
#         )
#     )

from dotenv import load_dotenv
import asyncio

from livekit import agents
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    RoomInputOptions,
    WorkerOptions,
)
from livekit.plugins import noise_cancellation
from livekit.plugins.google import realtime

from prompts import AGENT_INSTRUCTION, SESSION_INSTRUCTION

load_dotenv(".env.local")


class Assistant(Agent):
    def __init__(self):
        super().__init__(
            instructions=AGENT_INSTRUCTION,
            llm=realtime.RealtimeModel(
                model="models/gemini-2.5-flash-native-audio-latest",
                voice="Aoede",
                temperature=0.8,
            ),
        )


async def entrypoint(ctx: JobContext):
    print("🟢 Job connected, waiting for user...")

    session = AgentSession()

    # Start agent session
    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_input_options=RoomInputOptions(
            audio_enabled=True,
            video_enabled=False,
            noise_cancellation=noise_cancellation.BVC(),
            close_on_disconnect=False,
        ),
    )

    # Connect to room
    await ctx.connect()

    user_joined = False
    participant_left = asyncio.Event()  # Event to track if participant leaves

    # Sync callback using asyncio.create_task for async code
    def on_participant_connected(participant):
        nonlocal user_joined
        if user_joined:
            return

        user_joined = True
        print(f"👤 User joined: {participant.identity}")

        # Run async session reply in background
        asyncio.create_task(
            session.generate_reply(instructions=SESSION_INSTRUCTION)
        )

    # Sync callback for participant leaving
    def on_participant_disconnected(participant):
        print(f"👋 Participant left: {participant.identity}")
        participant_left.set()  # signal the loop to exit

    # Register callbacks
    ctx.room.on("participant_connected", on_participant_connected)
    ctx.room.on("participant_disconnected", on_participant_disconnected)

    # Keep the job alive until the participant disconnects
    await participant_left.wait()
    print("🔴 Job finished, participant disconnected.")


if __name__ == "__main__":
    agents.cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
        )
    )
