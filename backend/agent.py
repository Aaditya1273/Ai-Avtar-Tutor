from dotenv import load_dotenv
from prompts import AGENT_INSTRUCTION, SESSION_INSTRUCTION
from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions
from livekit.plugins import (
    google,
    cartesia,
    deepgram,
    noise_cancellation,
    silero,
)
from mcp_client import MCPServerSse
from mcp_client.agent_tools import MCPToolsIntegration
import os
from tools import open_url
from livekit.plugins import tavus
import asyncio

load_dotenv()


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=AGENT_INSTRUCTION)
        print("Assistant initialized with instructions")


async def entrypoint(ctx: agents.JobContext):
    print(f"=== AGENT STARTING ===")
    print(f"Room: {ctx.room.name}")
    print(f"Room URL: {ctx.room.sid}")
    
    # Check all environment variables
    required_env_vars = [
        "LIVEKIT_API_KEY",
        "LIVEKIT_API_SECRET", 
        "LIVEKIT_URL",
        "TAVUS_API_KEY",
        "REPLICA_ID",
        "PERSONA_ID"
    ]
    
    print("\n=== Environment Variables Check ===")
    missing_vars = []
    for var in required_env_vars:
        value = os.environ.get(var)
        if value:
            print(f"✓ {var}: {'*' * min(len(value), 10)}...")
        else:
            print(f"✗ {var}: Missing")
            missing_vars.append(var)
    
    if missing_vars:
        print(f"\n⚠️  Missing environment variables: {', '.join(missing_vars)}")
    
    try:
        # Create session
        print("\n=== Creating AgentSession ===")
        session = AgentSession(
            stt=deepgram.STT(model="nova-3", language="multi"),
            llm=google.LLM(model="gemini-1.5-flash"),
            tts=cartesia.TTS(model="sonic-2", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02"),
            vad=silero.VAD.load(),
        )
        print("✓ AgentSession created")

        # Setup MCP server
        print("\n=== Setting up MCP Server ===")
        mcp_server = MCPServerSse(
            params={"url": os.environ.get("N8N_MCP_SERVER_URL")},
            cache_tools_list=True,
            name="SSE MCP Server"
        )
        
        agent = await MCPToolsIntegration.create_agent_with_tools(
            agent_class=Assistant,
            mcp_servers=[mcp_server]
        )
        print("✓ Agent with MCP tools created")

        # Tavus Avatar Setup
        replica_id = os.environ.get("REPLICA_ID")
        persona_id = os.environ.get("PERSONA_ID") 
        api_key = os.environ.get("TAVUS_API_KEY")
        
        print(f"\n=== Tavus Avatar Setup ===")
        print(f"REPLICA_ID: {'✓ Set' if replica_id else '✗ Missing'}")
        print(f"PERSONA_ID: {'✓ Set' if persona_id else '✗ Missing'}")
        print(f"TAVUS_API_KEY: {'✓ Set' if api_key else '✗ Missing'}")
        
        avatar_session = None
        if replica_id and persona_id and api_key:
            try:
                print("Initializing Tavus avatar...")
                avatar_session = tavus.AvatarSession(
                    replica_id=replica_id,  
                    persona_id=persona_id,  
                    api_key=api_key
                )
                print("✓ Avatar session created")
                
                print("Starting avatar in room...")
                await avatar_session.start(session, room=ctx.room)
                print("✓ Avatar started successfully!")
                
            except Exception as e:
                print(f"✗ Error starting avatar: {e}")
                print(f"Error type: {type(e).__name__}")
                import traceback
                traceback.print_exc()
                print("Continuing without avatar...")
                avatar_session = None
        else:
            print("✗ Skipping avatar - missing Tavus credentials")

        # Start the agent session
        print(f"\n=== Starting Agent Session ===")
        await session.start(
            room=ctx.room,
            agent=agent,
            room_input_options=RoomInputOptions(
                noise_cancellation=noise_cancellation.BVC(), 
            ),
        )
        print("✓ Agent session started")

        # Generate initial reply
        print("Generating initial reply...")
        await session.generate_reply(
            instructions=SESSION_INSTRUCTION,
        )
        print("✓ Initial reply generated")
        
        print(f"\n🎉 Agent fully initialized and ready!")
        print(f"Room: {ctx.room.name}")
        print(f"Avatar: {'✓ Active' if avatar_session else '✗ Not available'}")
        
        # Keep the agent alive
        while True:
            await asyncio.sleep(1)
            
    except Exception as e:
        print(f"\n💥 FATAL ERROR in entrypoint: {e}")
        print(f"Error type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    print("Starting LiveKit Agent...")
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))