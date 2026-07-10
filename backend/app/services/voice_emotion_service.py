"""Voice emotion analysis — acoustic feature extraction and emotion fusion.

Extracts prosodic features (pitch, energy, MFCC, spectral) from raw audio
and fuses them with text-based emotion analysis for multimodal perception.
"""

import io
import logging
import math
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)

# ── Feature flag ─────────────────────────────────────────────────

_librosa_available = False
try:
    import librosa

    _librosa_available = True
except ImportError:
    logger.warning("librosa not installed — voice emotion analysis disabled")


# ── Data structures ──────────────────────────────────────────────


@dataclass
class VoiceFeatures:
    """Acoustic features extracted from a speech segment."""

    pitch_mean: float  # Mean fundamental frequency (Hz)
    pitch_std: float  # F0 variability
    energy_rms: float  # Root-mean-square energy
    energy_std: float  # Energy variability
    speaking_rate: float  # Estimated syllables/second
    mfcc_delta_mean: float  # Mean MFCC delta (timbre change rate)
    spectral_centroid_mean: float  # Brightness of voice
    zero_crossing_rate: float  # Voice quality indicator

    @classmethod
    def empty(cls) -> "VoiceFeatures":
        """Return a neutral-feature placeholder."""
        return cls(
            pitch_mean=0,
            pitch_std=0,
            energy_rms=0,
            energy_std=0,
            speaking_rate=0,
            mfcc_delta_mean=0,
            spectral_centroid_mean=0,
            zero_crossing_rate=0,
        )


@dataclass
class VoiceEmotion:
    """Voice-derived emotion estimate."""

    valence: float  # Positive/negative (-1 to 1)
    arousal: float  # Calm/excited (0 to 1)
    stress_score: float  # Voice stress indicator (0 to 1)
    confidence: float  # Overall confidence in the estimate (0 to 1)

    @classmethod
    def neutral(cls) -> "VoiceEmotion":
        return cls(valence=0.0, arousal=0.3, stress_score=0.0, confidence=0.0)


# ── Feature extraction ───────────────────────────────────────────


def extract_features(audio_bytes: bytes, sample_rate: int = 16000) -> VoiceFeatures | None:
    """Extract acoustic features from raw audio bytes.

    Args:
        audio_bytes: Raw PCM audio data (16-bit, mono preferred).
        sample_rate: Sample rate in Hz (default 16000).

    Returns:
        VoiceFeatures or None if extraction fails.
    """
    if not _librosa_available:
        return None

    try:
        # Load audio from bytes
        audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32)
        if len(audio_np) < sample_rate * 0.5:  # Need at least 0.5s
            return None

        # Normalize
        audio_np = audio_np / (np.max(np.abs(audio_np)) + 1e-8)

        # ── Pitch (F0) ─────────────────────────────────────────
        f0, voiced_flag, _ = librosa.pyin(
            audio_np,
            fmin=librosa.note_to_hz("C2"),
            fmax=librosa.note_to_hz("C7"),
            sr=sample_rate,
        )
        f0_voiced = f0[voiced_flag] if len(f0) > 0 else np.array([])

        pitch_mean = float(np.mean(f0_voiced)) if len(f0_voiced) > 0 else 0.0
        pitch_std = float(np.std(f0_voiced)) if len(f0_voiced) > 0 else 0.0

        # ── Energy (RMS) ───────────────────────────────────────
        rms = librosa.feature.rms(y=audio_np).flatten()
        energy_rms = float(np.mean(rms))
        energy_std = float(np.std(rms))

        # ── Spectral features ──────────────────────────────────
        spectral_centroid = librosa.feature.spectral_centroid(
            y=audio_np, sr=sample_rate
        ).flatten()
        centroid_mean = float(np.mean(spectral_centroid))

        zcr = librosa.feature.zero_crossing_rate(audio_np).flatten()
        zcr_mean = float(np.mean(zcr))

        # ── MFCC delta (timbre change rate) ────────────────────
        mfcc = librosa.feature.mfcc(y=audio_np, sr=sample_rate, n_mfcc=13)
        mfcc_delta = librosa.feature.delta(mfcc)
        mfcc_delta_mean = float(np.mean(np.abs(mfcc_delta)))

        # ── Speaking rate (estimated from energy peaks) ────────
        peak_count = _count_energy_peaks(rms)
        duration = len(audio_np) / sample_rate
        speaking_rate = peak_count / max(duration, 0.5)

        return VoiceFeatures(
            pitch_mean=pitch_mean,
            pitch_std=pitch_std,
            energy_rms=energy_rms,
            energy_std=energy_std,
            speaking_rate=speaking_rate,
            mfcc_delta_mean=mfcc_delta_mean,
            spectral_centroid_mean=centroid_mean,
            zero_crossing_rate=zcr_mean,
        )

    except Exception as exc:
        logger.warning("Voice feature extraction failed: %s", exc)
        return None


def _count_energy_peaks(rms: np.ndarray, threshold_factor: float = 1.5) -> int:
    """Count syllable-like energy peaks."""
    if len(rms) < 3:
        return 0
    threshold = np.mean(rms) * threshold_factor
    peaks = 0
    for i in range(1, len(rms) - 1):
        if rms[i] > threshold and rms[i] > rms[i - 1] and rms[i] > rms[i + 1]:
            peaks += 1
    return peaks


# ── Emotion estimation ───────────────────────────────────────────


def estimate_emotion(features: VoiceFeatures) -> VoiceEmotion:
    """Estimate emotional dimensions from acoustic features.

    Heuristic rules (research-backed):
    - High pitch + high pitch variability → high arousal (excited/stressed)
    - Low pitch + monotone → low arousal (calm/sad)
    - High energy + fast rate → high arousal
    - High jitter (pitch_std) + high mfcc_delta → stress
    - Low pitch + slow rate + low energy → sadness (low valence)
    """
    if features.pitch_mean == 0:
        return VoiceEmotion.neutral()

    # ── Arousal: function of pitch, energy, and rate ────────────
    # Normalize pitch: typical speech F0 is 85-255 Hz
    pitch_norm = min(1.0, max(0.0, (features.pitch_mean - 85) / 170))
    energy_norm = min(1.0, features.energy_rms * 5)
    rate_norm = min(1.0, features.speaking_rate / 6.0)

    arousal = 0.4 * pitch_norm + 0.3 * energy_norm + 0.3 * rate_norm

    # ── Valence: harder to estimate from voice alone ────────────
    # Use a conservative estimate based on pitch variability
    # High monotone → slightly negative; high expressiveness → neutral+
    pitch_var_norm = min(1.0, features.pitch_std / 50)
    valence = 0.3 * pitch_var_norm - 0.1  # Conservative: ~(-0.1 to 0.2)

    # ── Stress: combination of high pitch, high variability ─────
    stress = (
        0.35 * pitch_norm
        + 0.25 * pitch_var_norm
        + 0.2 * min(1.0, features.mfcc_delta_mean * 10)
        + 0.2 * energy_norm
    )
    stress_score = min(1.0, max(0.0, stress))

    # ── Confidence based on feature quality ─────────────────────
    confidence = 0.5  # Moderate — voice-only estimates are unreliable

    return VoiceEmotion(
        valence=round(valence, 3),
        arousal=round(arousal, 3),
        stress_score=round(stress_score, 3),
        confidence=round(confidence, 3),
    )


# ── Multimodal fusion ────────────────────────────────────────────


def fuse_emotions(
    text_emotion: str,
    text_score: float,
    voice_emotion: VoiceEmotion | None,
    voice_confidence: float = 0.0,
) -> dict[str, object]:
    """Fuse text-based and voice-based emotion estimates.

    When voice analysis is available, it can:
    - Detect stress signals not present in text (e.g., calm words + shaky voice)
    - Adjust emotion intensity based on vocal cues
    - Flag potential hidden distress

    Returns a dict with fused emotion, score, and any voice-specific flags.
    """
    flags: list[str] = []

    if voice_emotion is None or voice_emotion.confidence == 0:
        return {
            "emotion": text_emotion,
            "emotion_score": text_score,
            "voice_emotion": None,
            "flags": [],
        }

    ve = voice_emotion

    # ── Fuse arousal ────────────────────────────────────────────
    # Text provides the emotion label (valence); voice adjusts intensity
    adjusted_score = text_score
    if ve.arousal > 0.7:
        adjusted_score = min(1.0, text_score + 0.15)
        flags.append("voice_high_arousal")
    elif ve.arousal < 0.2:
        adjusted_score = max(0.0, text_score - 0.1)
        flags.append("voice_low_arousal")

    # ── Hidden stress detection ─────────────────────────────────
    # Calm words + stressed voice = potential hidden distress
    if text_emotion == "neutral" and ve.stress_score > 0.6:
        flags.append("voice_stress_mismatch")
        adjusted_score = max(adjusted_score, 0.6)

    # ── Voice + text agreement ──────────────────────────────────
    voice_conflict = False
    if text_emotion == "stress" and ve.stress_score > 0.5:
        flags.append("voice_text_agree_stress")
    elif text_emotion == "neutral" and ve.arousal > 0.8:
        voice_conflict = True
        flags.append("voice_text_conflict")

    return {
        "emotion": text_emotion,
        "emotion_score": round(adjusted_score, 3),
        "voice_emotion": {
            "valence": ve.valence,
            "arousal": ve.arousal,
            "stress_score": ve.stress_score,
            "confidence": ve.confidence,
        },
        "voice_conflict": voice_conflict,
        "flags": flags,
    }
