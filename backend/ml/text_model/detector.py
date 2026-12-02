"""Text Forensics & Clone Detection Orchestrator for CloneLens"""
import time
from typing import Dict, Any, Optional
from backend.app.core.config import settings
from backend.ml.text_model.preprocessor import TextFeatureExtractor
from backend.ml.text_model.llm_provider import get_llm_provider, BaseLLMProvider


class TextInferenceEngine:
    """
    Orchestrates text stylometric preprocessing, multi-provider LLM inference,
    and calibrated probability calculation.
    """

    def __init__(self):
        self.provider_name = settings.LLM_PROVIDER
        self.provider: BaseLLMProvider = get_llm_provider(
            provider_name=settings.LLM_PROVIDER,
            api_key=settings.LLM_API_KEY or settings.GEMINI_API_KEY or settings.OPENAI_API_KEY,
            model_name=settings.LLM_MODEL_NAME,
            base_url=settings.LLM_BASE_URL,
        )

    def reload_provider(
        self,
        provider_name: Optional[str] = None,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None
    ) -> None:
        """Dynamically reconfigures or reloads the active LLM provider."""
        self.provider_name = provider_name or settings.LLM_PROVIDER
        self.provider = get_llm_provider(
            provider_name=self.provider_name,
            api_key=api_key or settings.LLM_API_KEY or settings.GEMINI_API_KEY or settings.OPENAI_API_KEY,
            model_name=model_name or settings.LLM_MODEL_NAME,
            base_url=base_url or settings.LLM_BASE_URL,
        )

    def analyze_text(
        self,
        text: str,
        provider_override: Optional[str] = None,
        model_override: Optional[str] = None,
        api_key_override: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes text stylometric analysis and LLM forensics.

        Args:
            text: Raw input string to analyze
            provider_override: Optional per-request provider override (e.g. 'gemini', 'openai')
            model_override: Optional specific model name override
            api_key_override: Optional specific API key override

        Returns:
            Structured text analysis result dictionary
        """
        start_time = time.time()

        # 1. Linguistic & Stylometric Feature Extraction
        features = TextFeatureExtractor.extract_features(text)

        # 2. Select Provider
        if provider_override or model_override or api_key_override:
            active_provider_name = provider_override or self.provider_name
            active_provider = get_llm_provider(
                provider_name=active_provider_name,
                api_key=api_key_override or settings.LLM_API_KEY or settings.GEMINI_API_KEY or settings.OPENAI_API_KEY,
                model_name=model_override or settings.LLM_MODEL_NAME,
                base_url=settings.LLM_BASE_URL
            )
        else:
            active_provider = self.provider
            active_provider_name = self.provider_name

        # 3. LLM / Stylometric Forensic Analysis
        provider_result = active_provider.analyze(text, features)
        if len(provider_result) == 4:
            auth_prob, ai_prob, reason, forensic_details = provider_result
        else:
            auth_prob, ai_prob, reason = provider_result[:3]
            forensic_details = {}

        # 4. Calibration & Prediction Derivation
        if auth_prob >= 0.70:
            prediction = "Human-written"
            confidence = auth_prob
        elif auth_prob < 0.50:
            prediction = "AI-Generated"
            confidence = ai_prob
        else:
            prediction = "Moderate / Borderline"
            confidence = max(auth_prob, ai_prob)

        # Generate key insights
        insights = []
        markers = forensic_details.get("synthetic_markers", []) or features.get("ai_phrases_detected", [])
        if markers:
            insights.append(f"Identified synthetic transition markers: {', '.join(str(m) for m in markers[:3])}")
        if features.get("sentence_length_std", 0) < 2.0 and features.get("sentence_count", 0) > 1:
            insights.append("Low sentence length burstiness indicates uniform machine cadence.")
        elif features.get("sentence_length_std", 0) >= 3.0:
            insights.append("Natural rhythmic clause and sentence length variation.")
        if features.get("shannon_entropy", 0) > 4.0:
            insights.append("High lexical entropy consistent with organic human vocabulary.")
        if auth_prob >= 0.70:
            insights.append("Linguistic syntax aligns with authentic human prose.")
        elif auth_prob < 0.50:
            insights.append("Elevated likelihood of LLM synthetic generation or templated drafting.")

        elapsed_ms = (time.time() - start_time) * 1000.0

        engine_title = forensic_details.get("engine") or f"CloneLens NLP Suite + {active_provider_name.upper()}"

        return {
            "prediction": prediction,
            "authenticity_probability": round(auth_prob, 4),
            "ai_generated_probability": round(ai_prob, 4),
            "confidence": round(confidence, 4),
            "model_name": engine_title,
            "provider": active_provider_name,
            "processing_time_ms": round(elapsed_ms, 2),
            "linguistic_features": features,
            "forensic_details": forensic_details,
            "explanation": f"Text analysis indicates {prediction.lower()} characteristics. {reason}",
            "key_insights": insights,
        }


# Global singleton instance
text_engine = TextInferenceEngine()
