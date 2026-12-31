# Voices for voiceovers

| Name | ElevenLabs voice_id | Type |
|---|---|---|
| Pranav | `44BT0Q0wRq2M9fcNwpje` | Cloned voice, private to the High on Dance ElevenLabs workspace |

## Using a voice
1. The ElevenLabs connector must be signed in to the workspace that owns the voice. Call `voices_list_mine` and check that the voice is listed. The ID alone does not give access.
2. Call `creative_generate_speech` with the `voice_id` above and the script. This spends ElevenLabs credits.
3. If the voice isn't listed, tell the person that this ElevenLabs account can't reach it and that they need to connect the right workspace. Never swap in another voice silently.

Use Pranav's voice only for reels Pranav has asked for or approved.

This repository is public: never commit voice recordings, API keys or passwords here.
