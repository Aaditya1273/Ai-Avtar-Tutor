import { useState, useCallback, useEffect } from "react";
import { LiveKitRoom, RoomAudioRenderer } from "@livekit/components-react";
import "@livekit/components-styles";
import AvatarVoiceAgent from "./AvatarVoiceAgent";
import "./LiveKitWidget.css";

const LiveKitWidget = ({ setShowSupport }) => {
  console.log('LiveKitWidget rendered');
  const [token, setToken] = useState(null);
  const [isConnecting, setIsConnecting] = useState(true);
  const [connect, setConnect] = useState(false);

  const getToken = useCallback(async () => {
    try {
      const name = "User";
      const roomName = "test-room";
      const timestamp = new Date().getTime();
      const randomId = Math.random().toString(36).substring(2, 15);
      
      console.log("Requesting new token...");
      
      // Use 'room' parameter to match backend expectation
      const url = `/api/getToken?room=${roomName}&name=${name}&t=${timestamp}&r=${randomId}`;
      console.log("Request URL:", url);
      
      const response = await fetch(url, {
        method: 'GET',
        headers: {
          'Cache-Control': 'no-cache, no-store, must-revalidate',
          'Pragma': 'no-cache',
          'Expires': '0'
        }
      });
      
      console.log("Response status:", response.status);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const tokenText = await response.text();
      console.log("Token received:", tokenText.substring(0, 50) + "...");
      
      setToken(tokenText);
      setConnect(true);
      setIsConnecting(false);
    } catch (error) {
      console.error('Failed to fetch token:', error);
      setIsConnecting(false);
    }
  }, []);

  useEffect(() => {
    console.log('LiveKitWidget useEffect triggered');
    if (token === null) {
      getToken();
    }
  }, [token, getToken]);

  return (
    <div className="modal-content">
      <div className="support-room">
        {isConnecting ? (
          <div className="connecting-status">
            <h2>Connecting to support...</h2>
            <button
              type="button"
              className="cancel-button"
              onClick={() => setShowSupport(false)}
            >
              Cancel
            </button>
          </div>
        ) : token ? (
          <LiveKitRoom
            serverUrl={import.meta.env.VITE_LIVEKIT_URL}
            token={token}
            connect={connect}
            video={false}
            audio={true}
            onDisconnected={() => {
              setToken(null);
              setConnect(false);
              setIsConnecting(true);
              setShowSupport(false);
            }}
          >
            <RoomAudioRenderer />
            <AvatarVoiceAgent />
          </LiveKitRoom>
        ) : (
          <div className="error-status">
            <h2>Failed to connect</h2>
            <button
              type="button"
              className="retry-button"
              onClick={() => {
                setIsConnecting(true);
                getToken();
              }}
            >
              Retry
            </button>
            <button
              type="button"
              className="cancel-button"
              onClick={() => setShowSupport(false)}
            >
              Cancel
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default LiveKitWidget;