# Import the Base declarative class so that all models share the same metadata instance.
from app.database.session import Base

# Import all models here so that they are registered on Base.metadata
# for Alembic migrations and automatic schema creation.
from app.models.user import User
from app.models.resume import Resume
from app.models.job_description import JobDescription
from app.models.jd_match import JDMatch
from app.models.application import Application
from app.models.email_contact import EmailContact
from app.models.email_template import EmailTemplate
from app.models.setting import Setting
from app.models.ats_report import ATSReport
from app.models.ats_score_report import ATSScoreReport
from app.models.email_campaign import EmailCampaignConfig, Campaign, EmailLog
from app.models.gmail_account import GmailAccount