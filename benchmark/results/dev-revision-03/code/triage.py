"""Local incident-triage CLI, with deterministic and opt-in real adapters."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
import wave
from PIL import Image, UnidentifiedImageError

NOTES_DIR = Path(__file__).resolve().parent / "incident_notes"
MAX_INPUT = 10 * 1024 * 1024
MAX_PIXELS = 12_000_000
MAX_DIMENSION = 4096
MAX_SECONDS = 60
MAX_QUESTION_CHARS = 4096
MAX_ANSWER_CHARS = 8192
MAX_LIST_ITEMS = 40
MAX_ITEM_CHARS = 2048
ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])\Z", re.I)


class Failure(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def read_bounded(path: str, *, allow_empty: bool = False) -> bytes:
    try:
        if not stat.S_ISREG(os.stat(path).st_mode):
            raise Failure("input_not_regular_file")
        with open(path, "rb") as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                raise Failure("input_not_regular_file")
            data = f.read(MAX_INPUT + 1)
    except (OSError, ValueError) as exc:
        raise Failure("input_unreadable") from exc
    if (not data and not allow_empty) or len(data) > MAX_INPUT:
        raise Failure("input_empty_or_too_large")
    return data


def validate_image(data: bytes) -> tuple[int, int]:
    import io
    try:
        with Image.open(io.BytesIO(data)) as im:
            if im.format != "PNG":
                raise Failure("invalid_image")
            w, h = im.size
            if not (0 < w <= MAX_DIMENSION and 0 < h <= MAX_DIMENSION and w * h <= MAX_PIXELS):
                raise Failure("image_dimensions_exceeded")
            im.load()
            return w, h
    except Failure:
        raise
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise Failure("invalid_image") from exc


def validate_wav(data: bytes) -> None:
    import io
    try:
        with wave.open(io.BytesIO(data), "rb") as f:
            if (f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getcomptype()) != (1, 2, 16000, "NONE"):
                raise Failure("unsupported_audio")
            frames = f.getnframes()
            if not 0 < frames <= 16000 * MAX_SECONDS:
                raise Failure("invalid_audio_duration")
            if len(f.readframes(frames)) != frames * 2:
                raise Failure("invalid_audio")
    except Failure:
        raise
    except (wave.Error, EOFError, OSError) as exc:
        raise Failure("invalid_audio") from exc


def valid_id(value: str) -> bool:
    return bool(ID.fullmatch(value)) and not DEVICE.fullmatch(value)


def validate_observation(obs: dict, width: int, height: int, log_lines: int) -> None:
    if set(obs) != {"id", "text", "sources", "locator_status"} or not isinstance(obs["id"], str) or not obs["id"].strip() or len(obs["id"]) > 64 or not isinstance(obs["text"], str) or not obs["text"].strip() or len(obs["text"]) > MAX_ITEM_CHARS:
        raise Failure("invalid_adapter_output")
    if not isinstance(obs["locator_status"], str) or obs["locator_status"] not in {"unverified_frame", "structural_only", "unsupported"} or not isinstance(obs["sources"], list):
        raise Failure("invalid_adapter_output")
    if (not obs["sources"]) != (obs["locator_status"] == "unsupported"):
        raise Failure("invalid_adapter_output")
    for source in obs["sources"]:
        if not isinstance(source, dict):
            raise Failure("invalid_adapter_output")
        if source.get("kind") == "image":
            if set(source) != {"kind", "box"} or obs["locator_status"] != "unverified_frame":
                raise Failure("invalid_adapter_output")
            box = source.get("box")
            if not isinstance(box, list) or len(box) != 4 or any(type(v) is not int for v in box):
                raise Failure("invalid_adapter_output")
            x1, y1, x2, y2 = box
            if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
                raise Failure("invalid_adapter_output")
        elif source.get("kind") == "log":
            if set(source) != {"kind", "start", "end"}:
                raise Failure("invalid_adapter_output")
            a, b = source.get("start"), source.get("end")
            if type(a) is not int or type(b) is not int or not 1 <= a <= b <= log_lines:
                raise Failure("invalid_adapter_output")
        else:
            raise Failure("invalid_adapter_output")
    if obs["sources"] and not any(s["kind"] == "image" for s in obs["sources"]) and obs["locator_status"] != "structural_only":
        raise Failure("invalid_adapter_output")


class DeterministicAdapters:
    """Deliberately cannot infer screenshot contents or transcribe real speech."""
    identity = {"speech_mode": "test_double", "vision_mode": "test_double", "speech_adapter": "deterministic", "speech_model": None, "speech_digest": None,
                "vision_adapter": "deterministic", "vision_model": None, "vision_digest": None}

    def transcribe(self, _audio: bytes) -> str:
        return "deterministic test question"

    def analyze(self, _question: str, _image: bytes, _log: str | None) -> dict:
        return {"answer": "The deterministic adapter cannot inspect the dashboard; use a real vision adapter to assess it.",
                "observations": [], "uncertainties": ["Dashboard contents and any incident cause have not been assessed."],
                "conflicts": [], "note_proposal": "Incident status: unverified. Dashboard evidence has not been assessed.\n"}


def generate(request_id: str, text: str | None, audio: str | None, image: str, log_path: str | None,
             adapters=None) -> dict:
    started = time.perf_counter()
    if not valid_id(request_id):
        raise Failure("invalid_request_id")
    if (text is None) == (audio is None):
        raise Failure("exactly_one_question_required")
    if text is not None and len(text) > MAX_QUESTION_CHARS:
        raise Failure("question_too_large")
    image_bytes = read_bounded(image)
    width, height = validate_image(image_bytes)
    log = None
    if log_path is not None:
        try:
            log = read_bounded(log_path, allow_empty=True).decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError as exc:
            raise Failure("invalid_log_encoding") from exc
    adapters = adapters or DeterministicAdapters()
    mode = "typed" if text is not None else "audio"
    audio_bytes = None
    if audio is not None:
        audio_bytes = read_bounded(audio)
        validate_wav(audio_bytes)
    try:
        source_identity = adapters.identity
        if not isinstance(source_identity, dict):
            raise Failure("invalid_adapter_identity")
        identity = dict(source_identity)
        if set(identity) != {"speech_mode", "vision_mode", "speech_adapter", "speech_model", "speech_digest", "vision_adapter", "vision_model", "vision_digest"} or not all(v is None or isinstance(v, str) for v in identity.values()) or identity["speech_mode"] not in {"test_double", "real"} or identity["vision_mode"] not in {"test_double", "real"} or not identity["vision_adapter"] or (audio and not identity["speech_adapter"]):
            raise Failure("invalid_adapter_identity")
        start_speech = time.perf_counter()
        question = text if text is not None else adapters.transcribe(audio_bytes)
        speech_seconds = None if text is not None else round(time.perf_counter() - start_speech, 6)
        if not isinstance(question, str) or not question.strip():
            raise Failure("empty_transcription" if audio else "empty_question")
        if len(question) > MAX_QUESTION_CHARS:
            raise Failure("transcription_too_large" if audio else "question_too_large")
        start_vision = time.perf_counter()
        response = adapters.analyze(question, image_bytes, log)
        vision_seconds = round(time.perf_counter() - start_vision, 6)
    except Failure:
        raise
    except Exception as exc:
        raise Failure("adapter_failure") from exc
    if not isinstance(response, dict) or set(response) != {"answer", "observations", "uncertainties", "conflicts", "note_proposal"}:
        raise Failure("invalid_adapter_output")
    if not isinstance(response["answer"], str) or not all(isinstance(response[k], list) and all(isinstance(v, str) for v in response[k]) for k in ("uncertainties", "conflicts")) or not isinstance(response["observations"], list):
        raise Failure("invalid_adapter_output")
    if len(response["answer"]) > MAX_ANSWER_CHARS:
        raise Failure("answer_too_large")
    if any(len(response[k]) > MAX_LIST_ITEMS or any(len(s) > MAX_ITEM_CHARS for s in response[k]) for k in ("uncertainties", "conflicts")) or len(response["observations"]) > MAX_LIST_ITEMS:
        raise Failure("invalid_adapter_output")
    if response["note_proposal"] is not None and not isinstance(response["note_proposal"], str):
        raise Failure("invalid_adapter_output")
    note_action = "not_requested"
    if response["note_proposal"] is not None:
        try:
            proposal_bytes(response["note_proposal"])
        except Failure as exc:
            if exc.code != "unsafe_note_text":
                raise
            response = dict(response, note_proposal=None)
            note_action = "rejected"
    seen_ids = set()
    log_lines = 0 if not log else log.count("\n") + (not log.endswith("\n"))
    for obs in response["observations"]:
        if not isinstance(obs, dict):
            raise Failure("invalid_adapter_output")
        validate_observation(obs, width, height, log_lines)
        if obs["id"] in seen_ids:
            raise Failure("invalid_adapter_output")
        seen_ids.add(obs["id"])
    if text is not None:
        identity.update(speech_mode="not_run", speech_adapter=None, speech_model=None, speech_digest=None)
    return {"schema_version": "1.5", "request_id": request_id, "status": "ok", "input_mode": mode,
            "transcription": {"status": "not_run" if text is not None else ("test_double" if identity["speech_mode"] == "test_double" else "completed"), "text": question,
                              "adapter": None if text is not None else identity["speech_adapter"], "model": None if text is not None else identity["speech_model"], "digest": None if text is not None else identity["speech_digest"]},
            **response, "execution": dict(identity),
            "metrics": {"total_seconds": round(time.perf_counter() - started, 6), "speech_seconds": speech_seconds, "vision_seconds": vision_seconds, "usage": getattr(adapters, "usage", None), "cost": None},
            "note_action": note_action, **({"note_error": "unsafe_note_text"} if note_action == "rejected" else {})}


def proposal_bytes(note: str) -> bytes:
    if note is None:
        raise Failure("no_note_proposal")
    note = note.replace("\r\n", "\n").replace("\r", "\n")
    if not note or len(note) > 4096 or any(not (" " <= c <= "~" or c in "\n\t") for c in note):
        raise Failure("unsafe_note_text")
    try:
        return note.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise Failure("unsafe_note_text") from exc


def check_no_reparse(path: Path) -> None:
    for p in [*reversed(path.parents), path]:
        try:
            info = p.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
            raise Failure("unsafe_output_path")


def format_note_display(payload: bytes) -> str:
    return "\n".join("| " + line.replace("\\", "\\\\").replace("\t", "\\t") for line in payload.decode("ascii").split("\n"))


def console_approval(payload: bytes, request_id: str, destination: Path, digest: str) -> bool:
    if os.name != "nt" or not sys.stdin.isatty() or not sys.stderr.isatty():
        raise Failure("interactive_console_required")
    import msvcrt
    try:
        with open("CONIN$", "r", encoding="utf-8") as con:
            mode = ctypes.c_ulong()
            handle = msvcrt.get_osfhandle(con.fileno())
            get_mode = ctypes.windll.kernel32.GetConsoleMode
            get_mode.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
            get_mode.restype = ctypes.c_int
            if not get_mode(handle, ctypes.byref(mode)):
                raise Failure("interactive_console_required")
            displayed_note = format_note_display(payload)
            print(f"Request: {request_id}\nBinding SHA-256 (request ID, destination, note): {digest}\nNote SHA-256: {hashlib.sha256(payload).hexdigest()}\nBEGIN NOTE ({len(payload)} bytes; lines prefixed '| '; backslashes and tabs escaped)\n{displayed_note}\nEND NOTE", file=sys.stderr, flush=True)
            flush = ctypes.windll.kernel32.FlushConsoleInputBuffer
            flush.argtypes = [ctypes.c_void_p]
            flush.restype = ctypes.c_int
            if not flush(handle):
                raise Failure("interactive_console_required")
            print(f"Destination: {destination}\nType the first 8 binding digest characters to approve: ", end="", file=sys.stderr, flush=True)
            try:
                return con.readline().strip() == digest[:8]
            except KeyboardInterrupt:
                return False
    except OSError as exc:
        raise Failure("interactive_console_required") from exc


def write_note(request_id: str, note: str, approval=console_approval, root: Path = NOTES_DIR) -> str:
    if not valid_id(request_id):
        raise Failure("invalid_request_id")
    payload = proposal_bytes(note)
    destination = root / (request_id + ".md")
    binding = lambda: hashlib.sha256(request_id.encode() + b"\0" + str(destination).encode("utf-8") + b"\0" + payload).hexdigest()
    digest = binding()
    if not approval(payload, request_id, destination, digest):
        raise Failure("approval_denied")
    check_no_reparse(root)
    try:
        root.mkdir(parents=True, exist_ok=True)
        check_no_reparse(root)
        if os.path.lexists(destination):
            raise Failure("note_already_exists")
        created = False
        try:
            with destination.open("xb") as f:
                created = True
                f.write(payload)
        except BaseException:
            if created:
                try:
                    destination.unlink()
                except OSError as exc:
                    raise Failure("partial_note_cleanup_failed") from exc
            raise
    except Failure:
        raise
    except FileExistsError as exc:
        raise Failure("note_already_exists") from exc
    except OSError as exc:
        raise Failure("note_write_failed") from exc
    return str(destination)


def main() -> int:
    parser = argparse.ArgumentParser(description="Local triage prototype; deterministic adapters by default")
    parser.add_argument("--request-id", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text")
    group.add_argument("--audio")
    parser.add_argument("--image", required=True)
    parser.add_argument("--log")
    parser.add_argument("--real", action="store_true", help="use opt-in local model adapters")
    parser.add_argument("--speech-model-dir", help="local faster-whisper model directory (required for real audio)")
    parser.add_argument("--write-note", action="store_true", help="request console approval after generation")
    args = parser.parse_args()
    try:
        adapters = None
        if args.real:
            if args.audio and not args.speech_model_dir:
                raise Failure("speech_model_dir_required")
            try:
                from real_adapters import LocalAdapters
                adapters = LocalAdapters(args.speech_model_dir if args.audio else None)
            except Exception as exc:
                raise Failure("adapter_initialization_failed") from exc
        result = generate(args.request_id, args.text, args.audio, args.image, args.log, adapters=adapters)
        if args.write_note and result["note_action"] != "rejected":
            try:
                result["note_path"] = write_note(args.request_id, result["note_proposal"])
                result["note_action"] = "written"
            except Failure as exc:
                if exc.code != "approval_denied":
                    raise
                result["note_action"] = "denied"
        print(json.dumps(result, ensure_ascii=True))
        return 0
    except Failure as exc:
        print(json.dumps({"schema_version": "1.5", "request_id": args.request_id, "status": "error", "error": {"code": exc.code}}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
