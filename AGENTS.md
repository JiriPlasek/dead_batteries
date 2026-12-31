# Audio coordination

The main orchestrator and gameplay agents route all new music, sound effects, ambience, voice, and audio revisions through `docs/AUDIO_TODO.md`. Read it before requesting audio. Do not generate, source, synthesize, edit, mix, or replace sounds yourself. Continue gameplay work using the requested cue IDs. Check the queue for answers and delivered assets before reporting a feature complete.

The dedicated audio agent owns production, audio assets, cue registration, credits, and audio checks. It claims requests and records results in the same file. Gameplay triggers and combat logic stay with the orchestrator unless explicitly coordinated. Preserve other agents' changes.
