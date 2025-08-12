import {
  useVoiceAssistant,
  BarVisualizer,
  VoiceAssistantControlBar,
  useTrackTranscription,
  useLocalParticipant,
  useTracks,
  VideoTrack,
  useParticipants,
} from "@livekit/components-react";
import { Track } from "livekit-client";
import { useEffect, useState } from "react";
import "./AvatarVoiceAgent.css";

const Message = ({ type, text }) => {
  return <div className="message">
    <strong className={`message-${type}`}>
      {type === "agent" ? "Agent: " : "You: "}
    </strong>
    <span className="message-text">{text}</span>
  </div>;
};

const AvatarVoiceAgent = () => {
  const { state, audioTrack, agentTranscriptions } = useVoiceAssistant();
  const localParticipant = useLocalParticipant();
  const participants = useParticipants();
  const { segments: userTranscriptions } = useTrackTranscription({
    publication: localParticipant.microphoneTrack,
    source: Track.Source.Microphone,
    participant: localParticipant.localParticipant,
  });
  
  // Get all video tracks
  const trackRefs = useTracks([Track.Source.Camera]);
  
  // Look for Tavus avatar participant (could have different names)
  const avatarTrackRef = trackRefs.find((trackRef) => 
    trackRef.participant.name?.toLowerCase().includes('tavus') ||
    trackRef.participant.name?.toLowerCase().includes('avatar') ||
    trackRef.participant.name?.toLowerCase().includes('agent') ||
    trackRef.participant.identity?.toLowerCase().includes('tavus') ||
    trackRef.participant.identity?.toLowerCase().includes('avatar')
  );

  const [messages, setMessages] = useState([]);

  // Debug logging
  useEffect(() => {
    console.log("=== AVATAR DEBUG INFO ===");
    console.log("Voice Assistant State:", state);
    console.log("All Participants:", participants.map(p => ({
      name: p.name,
      identity: p.identity,
      isAgent: p.isAgent,
      hasVideo: p.videoTrackPublications.size > 0,
      hasAudio: p.audioTrackPublications.size > 0
    })));
    console.log("Track Refs:", trackRefs.map(t => ({
      name: t.participant.name,
      identity: t.participant.identity,
      source: t.source
    })));
    console.log("Avatar Track Found:", !!avatarTrackRef);
    if (avatarTrackRef) {
      console.log("Avatar Participant:", {
        name: avatarTrackRef.participant.name,
        identity: avatarTrackRef.participant.identity
      });
    }
  }, [state, participants, trackRefs, avatarTrackRef]);

  useEffect(() => {
    const allMessages = [
      ...(agentTranscriptions?.map((t) => ({ ...t, type: "agent" })) ?? []),
      ...(userTranscriptions?.map((t) => ({ ...t, type: "user" })) ?? []),
    ].sort((a, b) => a.firstReceivedTime - b.firstReceivedTime);
    setMessages(allMessages);
  }, [agentTranscriptions, userTranscriptions]);

  return (
    <div className="voice-assistant-container">
      <div className="avatar-section">
        {avatarTrackRef ? (
          <div className="avatar-video">
            <VideoTrack trackRef={avatarTrackRef} />
            <div className="avatar-status">✓ Avatar Connected</div>
          </div>
        ) : (
          <div className="avatar-placeholder">
            <div className="loading-animation">
              <div className="loading-dots">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
            <div className="avatar-status">
              {state === "listening" ? "Calling the Concierge..." : 
               state === "speaking" ? "Agent is responding..." :
               participants.length > 1 ? "Looking for avatar..." : "Connecting..."}
            </div>
            {participants.length > 1 && (
              <div className="debug-info">
                <small>
                  Connected participants: {participants.map(p => p.name || p.identity).join(', ')}
                </small>
              </div>
            )}
          </div>
        )}
      </div>

      <div className="visualizer-container">
        <BarVisualizer state={state} barCount={5} trackRef={audioTrack} />
      </div>

      <div className="messages-container">
        {messages.map((msg, index) => (
          <Message key={index} type={msg.type} text={msg.text} />
        ))}
      </div>

      <div className="control-section">
        <VoiceAssistantControlBar />
      </div>
    </div>
  );
};

export default AvatarVoiceAgent;