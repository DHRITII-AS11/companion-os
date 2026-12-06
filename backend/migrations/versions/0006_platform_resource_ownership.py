"""Backfill existing private platform resources into principal ownership."""
from alembic import op
import sqlalchemy as sa

revision = "0006_platform_resource_ownership"
down_revision = "0005_daily_os_user_ownership"
branch_labels = None
depends_on = None

PRIVATE_RESOURCE_TYPES = ["learner_profile","learner_goal","daily_recommendation","daily_schedule","activity_event","lesson_progress","academy_mission","evidence_item","academy_project","academy_team","career_profile","engineering_attempt","engineering_reward","engineering_achievement","pattern_reward","pattern_attempt","daily_challenge","engineering_interview","assessment","knowledge_document","learning_path","skill","knowledge_quiz","workspace","workspace_task","project_artifact","project_milestone","project_evidence","mission_submission","mission_review"]

def upgrade():
    bind = op.get_bind()
    # Existing single-user data belongs to the established local principal.
    # Null-owner rows remain reserved for intentionally shared catalogue/system data.
    bind.execute(
        sa.text("UPDATE resources SET owner_id='local' WHERE owner_id IS NULL AND resource_type IN :types")
        .bindparams(sa.bindparam("types", expanding=True)),
        {"types": PRIVATE_RESOURCE_TYPES},
    )

def downgrade():
    bind = op.get_bind()
    bind.execute(
        sa.text("UPDATE resources SET owner_id=NULL WHERE owner_id='local' AND resource_type IN :types")
        .bindparams(sa.bindparam("types", expanding=True)),
        {"types": PRIVATE_RESOURCE_TYPES},
    )
