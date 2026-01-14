# def main():
#     print("Hello from livekit-prec!")


# if __name__ == "__main__":
#     main()


from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from livekit.api import AccessToken
from livekit.api.access_token import VideoGrants
import os
from dotenv import load_dotenv
import uvicorn
import logging
import httpx

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

load_dotenv(".env.local")
logger.info("Environment variables loaded")

app = FastAPI()

# Enable CORS for your React app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TokenRequest(BaseModel):
    room: str = "agent-room"
    username: str = "user"

@app.post("/token")
async def get_token(request: TokenRequest):
    """Generate a LiveKit access token for the client"""
    try:
        api_key = os.getenv("LIVEKIT_API_KEY")
        api_secret = os.getenv("LIVEKIT_API_SECRET")
        livekit_url = os.getenv("LIVEKIT_URL", "wss://localhost:7880")
        
        logger.debug(f"API Key present: {bool(api_key)}")
        logger.debug(f"API Secret present: {bool(api_secret)}")
        logger.debug(f"LiveKit URL: {livekit_url}")
        
        if not api_key or not api_secret:
            detail = f"Missing credentials - API_KEY: {bool(api_key)}, API_SECRET: {bool(api_secret)}"
            logger.error(detail)
            raise HTTPException(status_code=500, detail=detail)
        
        # Create video grants
        video_grants = VideoGrants(
            room_join=True,
            room=request.room
        )
        
        # AccessToken takes (api_key, api_secret, grants=None, identity=None, name=None, metadata=None)
        token = AccessToken(api_key, api_secret, grants=video_grants)
        token.identity = request.username
        
        token_jwt = token.to_jwt()
        logger.info(f"Token generated successfully for room: {request.room}, user: {request.username}")
        logger.debug(f"Token JWT: {token_jwt[:50]}...")  # First 50 chars of token
        
        # Verify token structure
        import json
        import base64
        try:
            # Decode payload (middle part of JWT)
            parts = token_jwt.split('.')
            if len(parts) == 3:
                payload = base64.urlsafe_b64decode(parts[1] + '==')
                logger.debug(f"Token payload: {payload.decode()}")
        except Exception as e:
            logger.debug(f"Could not decode payload: {e}")
        
        # Dispatch agent job
        try:
            logger.info(f"Dispatching agent job for room: {request.room}")
            
            # Convert wss:// to https:// for REST API
            rest_url = livekit_url.replace("wss://", "https://").replace("ws://", "http://")
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                job_response = await client.post(
                    f"{rest_url}/twirp/livekit.Agents/CreateJob",
                    json={
                        "room": request.room,
                        "participant_identity": request.username,
                    },
                    headers={
                        "Authorization": f"Bearer {token_jwt}",
                        "Content-Type": "application/json"
                    }
                )
                
                if job_response.status_code != 200:
                    logger.warning(f"Job dispatch returned status {job_response.status_code}: {job_response.text}")
                else:
                    logger.info(f"Agent job dispatched successfully: {job_response.json()}")
        except Exception as e:
            logger.warning(f"Could not dispatch job (agent may still work): {e}")
        
        return {
            "token": token_jwt,
            "url": livekit_url
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating token: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok"}

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "LiveKit Agent API is running"}

if __name__ == "__main__":
    print("Starting LiveKit Agent API server...")
    uvicorn.run(app, host="0.0.0.0", port=8000)