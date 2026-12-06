"""Backfill legacy learner-created Academy records to the local principal."""
from alembic import op
import sqlalchemy as sa
revision = "0008_academy_resource_owner_backfill"
down_revision = "0007_core_record_ownership"
branch_labels = None
depends_on = None

PRIVATE_TYPES = ["course", "lesson", "lesson_progress", "assessment", "evidence_item", "academy_mission", "academy_project", "academy_team", "career_profile", "engineering_attempt", "engineering_reward", "engineering_achievement", "pattern_reward", "pattern_attempt", "daily_challenge", "engineering_interview", "knowledge_document", "knowledge_quiz", "learning_path", "skill", "workspace", "workspace_task", "project_artifact", "project_milestone", "project_evidence", "mission_submission", "mission_review", "incident_session", "task", "content_draft", "media_job", "agent_tool_execution", "agent_plan", "integration_secret", "oauth_state", "payment", "payment_subscription"]

def upgrade():
    bind = op.get_bind()
    bind.execute(sa.text("UPDATE resources SET owner_id='local' WHERE owner_id IS NULL AND resource_type IN :types").bindparams(sa.bindparam("types", expanding=True)), {"types": PRIVATE_TYPES})

def downgrade():
    bind = op.get_bind()
    bind.execute(sa.text("UPDATE resources SET owner_id=NULL WHERE owner_id='local' AND resource_type IN :types").bindparams(sa.bindparam("types", expanding=True)), {"types": PRIVATE_TYPES})