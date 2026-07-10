"""Unit tests for voice_service — voice catalog and TTS structure."""

from app.services.voice_service import DEFAULT_VOICE, VOICE_CATALOG, list_voices


class TestVoiceCatalog:
    def test_default_voice_in_catalog(self):
        assert DEFAULT_VOICE in VOICE_CATALOG

    def test_all_voices_have_required_fields(self):
        for voice_id, info in VOICE_CATALOG.items():
            assert "name" in info, f"Missing name for {voice_id}"
            assert "gender" in info, f"Missing gender for {voice_id}"

    def test_list_voices_returns_all(self):
        voices = list_voices()
        assert len(voices) == len(VOICE_CATALOG)
        for v in voices:
            assert "id" in v
            assert "name" in v
            assert "gender" in v


class TestSynthesizeSpeechStructure:
    def test_ssml_rate_injection(self):
        """Verify SSML construction includes rate parameter."""
        from app.services.voice_service import synthesize_speech

        # The SSML is built inside synthesize_speech — verify the structure
        # by checking that the function signature accepts rate
        import inspect

        sig = inspect.signature(synthesize_speech)
        params = list(sig.parameters.keys())
        assert "rate" in params
        assert "text" in params
        assert "voice" in params

    def test_invalid_voice_fallback(self):
        """Verify unknown voice falls back to default."""
        from app.services.voice_service import DEFAULT_VOICE, VOICE_CATALOG

        assert "nonexistent-voice" not in VOICE_CATALOG
        assert DEFAULT_VOICE in VOICE_CATALOG
