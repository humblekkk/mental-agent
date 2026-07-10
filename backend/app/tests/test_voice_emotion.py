"""Unit tests for voice_emotion_service."""

import numpy as np

from app.services.voice_emotion_service import (
    VoiceEmotion,
    VoiceFeatures,
    _count_energy_peaks,
    estimate_emotion,
    fuse_emotions,
)


class TestVoiceFeatures:
    def test_empty_placeholder(self):
        f = VoiceFeatures.empty()
        assert f.pitch_mean == 0
        assert f.energy_rms == 0
        assert f.speaking_rate == 0


class TestEstimateEmotion:
    def test_empty_features_returns_neutral(self):
        f = VoiceFeatures.empty()
        result = estimate_emotion(f)
        assert result.valence == 0.0
        assert result.stress_score == 0.0

    def test_high_arousal_features(self):
        f = VoiceFeatures(
            pitch_mean=200,
            pitch_std=30,
            energy_rms=0.5,
            energy_std=0.1,
            speaking_rate=5.0,
            mfcc_delta_mean=0.1,
            spectral_centroid_mean=3000,
            zero_crossing_rate=0.05,
        )
        result = estimate_emotion(f)
        assert result.arousal > 0.5  # High arousal

    def test_low_energy_calm(self):
        f = VoiceFeatures(
            pitch_mean=100,
            pitch_std=10,
            energy_rms=0.05,
            energy_std=0.01,
            speaking_rate=2.0,
            mfcc_delta_mean=0.02,
            spectral_centroid_mean=1000,
            zero_crossing_rate=0.02,
        )
        result = estimate_emotion(f)
        assert result.arousal < 0.4  # Low arousal


class TestFuseEmotions:
    def test_no_voice_returns_text_only(self):
        result = fuse_emotions("stress", 0.7, None)
        assert result["emotion"] == "stress"
        assert result["emotion_score"] == 0.7
        assert result["flags"] == []

    def test_neutral_text_stressed_voice(self):
        ve = VoiceEmotion(valence=0.0, arousal=0.8, stress_score=0.7, confidence=0.5)
        result = fuse_emotions("neutral", 0.2, ve)
        assert "voice_stress_mismatch" in result["flags"]
        assert result["emotion_score"] > 0.5  # Boosted by voice stress

    def test_stress_agreement(self):
        ve = VoiceEmotion(valence=-0.2, arousal=0.7, stress_score=0.6, confidence=0.5)
        result = fuse_emotions("stress", 0.8, ve)
        assert "voice_text_agree_stress" in result["flags"]

    def test_high_arousal_boosts_score(self):
        ve = VoiceEmotion(valence=0.0, arousal=0.9, stress_score=0.3, confidence=0.5)
        result = fuse_emotions("neutral", 0.3, ve)
        assert "voice_high_arousal" in result["flags"]
        assert result["emotion_score"] > 0.3


class TestEnergyPeaks:
    def test_count_peaks(self):
        rms = np.array([0.1, 0.5, 0.2, 0.6, 0.1, 0.4, 0.1])
        count = _count_energy_peaks(rms)
        assert count >= 0

    def test_short_array(self):
        count = _count_energy_peaks(np.array([0.1]))
        assert count == 0
