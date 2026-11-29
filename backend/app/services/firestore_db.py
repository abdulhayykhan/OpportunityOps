"""Firestore persistence service with clean in-memory fallback for local tests."""

from datetime import datetime, timezone
import uuid
import firebase_admin
from firebase_admin import firestore
from app.config import get_settings
from app.models.schemas import ActionPlan, VerificationResult


class FirestoreService:
    """Manages OpportunityOps applications and scam audit logs in Firestore."""

    def __init__(self) -> None:
        self._client = None
        self._memory_apps: dict[str, dict] = {}
        self._init_client()

    def _init_client(self) -> None:
        settings = get_settings()
        try:
            if not firebase_admin._apps:
                firebase_admin.initialize_app(options={"projectId": settings.google_cloud_project})
            self._client = firestore.client()
        except Exception:
            self._client = None

    @property
    def is_firestore_active(self) -> bool:
        return self._client is not None

    def save_application(self, plan: ActionPlan) -> ActionPlan:
        """Persist an approved application package to Firestore."""
        app_id = plan.id or str(uuid.uuid4())[:12]
        created_at = plan.created_at or datetime.now(timezone.utc).isoformat()
        updated = plan.model_copy(update={"id": app_id, "created_at": created_at})
        payload = updated.model_dump()

        if self._client is not None:
            try:
                self._client.collection("applications").document(app_id).set(payload)
                return updated
            except Exception:
                pass

        self._memory_apps[app_id] = payload
        return updated

    def list_applications(self, user_id: str) -> list[ActionPlan]:
        """List saved applications for a given student/demo user."""
        records: list[dict] = []
        if self._client is not None:
            try:
                docs = (
                    self._client.collection("applications")
                    .where("user_id", "==", user_id)
                    .stream()
                )
                records = [doc.to_dict() for doc in docs if doc.exists]
            except Exception:
                records = [v for v in self._memory_apps.values() if v.get("user_id") == user_id]
        else:
            records = [v for v in self._memory_apps.values() if v.get("user_id") == user_id]

        records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        return [ActionPlan.model_validate(r) for r in records]

    def update_application_status(self, app_id: str, user_id: str, status: str) -> ActionPlan | None:
        """Update tracker status (Pending Approval | Approved | Submitted)."""
        if self._client is not None:
            try:
                ref = self._client.collection("applications").document(app_id)
                snap = ref.get()
                if snap.exists and snap.to_dict().get("user_id") == user_id:
                    ref.update({"status": status})
                    data = snap.to_dict()
                    data["status"] = status
                    return ActionPlan.model_validate(data)
            except Exception:
                pass

        existing = self._memory_apps.get(app_id)
        if existing and existing.get("user_id") == user_id:
            existing["status"] = status
            return ActionPlan.model_validate(existing)
        return None

    def delete_application(self, app_id: str, user_id: str) -> bool:
        """Delete an application record belonging to user_id."""
        if self._client is not None:
            try:
                ref = self._client.collection("applications").document(app_id)
                snap = ref.get()
                if snap.exists and snap.to_dict().get("user_id") == user_id:
                    ref.delete()
                    return True
            except Exception:
                pass

        existing = self._memory_apps.get(app_id)
        if existing and existing.get("user_id") == user_id:
            del self._memory_apps[app_id]
            return True
        return False

    def log_scam_check(self, user_id: str, query: str, result: VerificationResult) -> None:
        """Log Scam Shield results for analytics and audit history."""
        if self._client is None:
            return
        try:
            self._client.collection("scam_logs").add({
                "user_id": user_id,
                "query": query[:1000],
                "trust_status": result.trust_status,
                "trust_score": result.trust_score,
                "domain": result.domain,
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        except Exception:
            pass


db_service = FirestoreService()
