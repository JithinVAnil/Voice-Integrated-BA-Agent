"""Live voice session with the Foundry voice agent — saves a pipeline-ready transcript.

Adapted from the agent's </> Get code sample (voice-to-requirements-agent).
Change vs original: every user/agent line is captured and written to
output/live_transcript.json at session end — ready for:
    python main.py --transcript output/live_transcript.json

Requires:
    pip install -r requirements-live.txt
    az login
Use a headset to reduce echo. Press Ctrl-C to stop.
"""

import asyncio
import base64
import json
import queue
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Final, Optional

import aiohttp
from azure.ai.projects.aio import AIProjectClient
from azure.ai.projects.aio.operations import AsyncRealtimeConnection
from azure.ai.projects.models import RealtimeServerEventType
from azure.core.pipeline.transport import AioHttpTransport
from azure.identity.aio import DefaultAzureCredential

SAMPLE_RATE: Final = 24000
CHUNK_SAMPLES: Final = 1200
PROJECT_ENDPOINT = "https://janil-6591-resource.services.ai.azure.com/api/projects/janil-6591"
AGENT_NAME = "voice-to-requirements-agent"

OUTPUT_PATH = Path(__file__).resolve().parent / "output" / "live_transcript.json"


def event_value(event: Any, name: str) -> Any:
    value = getattr(event, name, None)
    if value is None and hasattr(event, "get"):
        value = event.get(name)
    return value


def audio_bytes(delta: Any) -> bytes:
    if isinstance(delta, bytes):
        return delta
    if isinstance(delta, str):
        return base64.b64decode(delta)
    raise RuntimeError("The service returned an unsupported audio delta.")


try:
    import pyaudio
except ImportError:  # pragma: no cover
    pyaudio = None  # type: ignore[assignment]


class TranscriptRecorder:
    """Captures speaker turns during the session."""

    def __init__(self) -> None:
        self.turns: list[dict] = []
        self.conversation_id: Optional[str] = None

    def add(self, speaker: str, content: str) -> None:
        content = (content or "").strip()
        if not content:
            return
        # Avoid duplicates (audio transcript events can repeat)
        if self.turns and self.turns[-1]["speaker"] == speaker and self.turns[-1]["content"] == content:
            return
        self.turns.append(
            {
                "speaker": speaker,
                "content": content,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    def save(self) -> Path:
        OUTPUT_PATH.parent.mkdir(exist_ok=True)
        payload = {
            "conversation_id": self.conversation_id,
            "agent": AGENT_NAME,
            "turns": self.turns,
        }
        OUTPUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return OUTPUT_PATH


class AudioProcessor:
    """Capture microphone PCM and play response PCM with barge-in support."""

    def __init__(self, connection: AsyncRealtimeConnection) -> None:
        self.connection = connection
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.audio = pyaudio.PyAudio()
        self.playback_queue: "queue.Queue[tuple[int, Optional[bytes]]]" = queue.Queue()
        self.playback_base = 0
        self.next_sequence = 0
        self.input_stream = None
        self.output_stream = None

    def next_sequence_number(self) -> int:
        sequence = self.next_sequence
        self.next_sequence += 1
        return sequence

    def start_capture(self) -> None:
        self.loop = asyncio.get_running_loop()

        def callback(in_data, _frame_count, _time_info, _status):
            assert self.loop is not None
            asyncio.run_coroutine_threadsafe(
                self.connection.input_audio_buffer.append(audio=in_data),
                self.loop,
            )
            return (None, pyaudio.paContinue)

        self.input_stream = self.audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=SAMPLE_RATE,
            input=True,
            frames_per_buffer=CHUNK_SAMPLES,
            stream_callback=callback,
        )

    def start_playback(self) -> None:
        remaining = b""

        def callback(_in_data, frame_count, _time_info, _status):
            nonlocal remaining
            wanted = frame_count * pyaudio.get_sample_size(pyaudio.paInt16)
            output = remaining[:wanted]
            remaining = remaining[wanted:]

            while len(output) < wanted:
                try:
                    sequence, data = self.playback_queue.get_nowait()
                except queue.Empty:
                    output += bytes(wanted - len(output))
                    continue
                if data is None:
                    break
                if sequence < self.playback_base:
                    remaining = b""
                    continue
                take = wanted - len(output)
                output += data[:take]
                remaining = data[take:]

            return (output, pyaudio.paContinue)

        self.output_stream = self.audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=SAMPLE_RATE,
            output=True,
            frames_per_buffer=CHUNK_SAMPLES,
            stream_callback=callback,
        )

    def queue_audio(self, pcm: bytes) -> None:
        self.playback_queue.put((self.next_sequence_number(), pcm))

    def skip_pending_audio(self) -> None:
        self.playback_base = self.next_sequence_number()

    def shutdown(self) -> None:
        if self.input_stream is not None:
            self.input_stream.stop_stream()
            self.input_stream.close()
        if self.output_stream is not None:
            self.skip_pending_audio()
            self.playback_queue.put((self.next_sequence_number(), None))
            self.output_stream.stop_stream()
            self.output_stream.close()
        self.audio.terminate()


async def run_microphone_session(client: AIProjectClient, recorder: TranscriptRecorder) -> Optional[str]:
    if pyaudio is None:
        raise RuntimeError("Install pyaudio to use the microphone sample.")

    conversation_id: Optional[str] = None
    # azure-ai-projects 2.12.0: client.beta.voice_agents.realtime -> client.voice_agents.realtime
    async with client.voice_agents.realtime.connect(agent_name=AGENT_NAME) as connection:
        audio = AudioProcessor(connection)
        try:
            audio.start_playback()
            audio.start_capture()
            print(f"Connected to voice agent: {AGENT_NAME}")
            print("Speak now. Talk over the response to interrupt it. Press Ctrl-C to stop.")

            async for event in connection:
                event_type = event_value(event, "type")
                if event_type == RealtimeServerEventType.INPUT_AUDIO_BUFFER_SPEECH_STARTED:
                    audio.skip_pending_audio()
                    print("(listening...)")
                elif event_type == RealtimeServerEventType.CONVERSATION_ITEM_INPUT_AUDIO_TRANSCRIPTION_COMPLETED:
                    text = event_value(event, "transcript") or ""
                    recorder.add("STAKEHOLDER", text)
                    print(f"You:   {text}")
                elif event_type == RealtimeServerEventType.RESPONSE_OUTPUT_AUDIO_DELTA:
                    audio.queue_audio(audio_bytes(event_value(event, "delta")))
                elif event_type == RealtimeServerEventType.RESPONSE_OUTPUT_AUDIO_TRANSCRIPT_DONE:
                    transcript = event_value(event, "transcript") or event_value(event, "text") or ""
                    recorder.add("AI_AGENT", transcript)
                    print(f"Agent: {transcript}")
                elif event_type == RealtimeServerEventType.SESSION_CREATED:
                    conversation_id = event_value(event, "conversation_id")
                    recorder.conversation_id = conversation_id
                elif event_type == RealtimeServerEventType.ERROR:
                    error = event_value(event, "error")
                    print("Session error: " f"{event_value(error, 'message') or 'unknown error'}")
        except (KeyboardInterrupt, asyncio.CancelledError):
            print("\nEnding session...")
        finally:
            audio.shutdown()

    return conversation_id


async def lifecycle() -> None:
    credential = DefaultAzureCredential()
    transport = AioHttpTransport(
        session=aiohttp.ClientSession(
            auto_decompress=False,
            headers={"Accept-Encoding": "gzip, deflate"},
        )
    )

    recorder = TranscriptRecorder()
    async with credential, AIProjectClient(
        endpoint=PROJECT_ENDPOINT,
        credential=credential,
        allow_preview=True,
        transport=transport,
    ) as client:
        conversation_id = await run_microphone_session(client, recorder)
        if conversation_id:
            print(f"Conversation id: {conversation_id}")

    path = recorder.save()
    print(f"\nTranscript saved: {path} ({len(recorder.turns)} turns)")
    print("Next: python main.py --transcript output/live_transcript.json")


if __name__ == "__main__":
    try:
        asyncio.run(lifecycle())
    except KeyboardInterrupt:
        print("\nInterrupted.")
