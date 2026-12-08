from pydantic import BaseModel, Field, HttpUrl
class ResearchRequest(BaseModel):
    company_url: HttpUrl
    agency_offer: str = Field(min_length=5, max_length=1500)
    ideal_customer_profile: str = Field(min_length=5, max_length=1500)
    target_industries: list[str] = []
    tone: str = "Professional and conversational"
class TechFinding(BaseModel):
    technologies: list[str] = []
    analytics: list[str] = []
    chat_tools: list[str] = []
    cms_or_platform: list[str] = []
    observable_opportunities: list[str] = []
class NewsItem(BaseModel):
    title: str
    link: str = ""
    published: str = ""
class CompanyDossier(BaseModel):
    company_name: str
    website: str
    summary: str
    offerings: list[str] = []
    value_propositions: list[str] = []
    contact_links: list[str] = []
    social_links: list[str] = []
    pages_crawled: list[str] = []
    technology: TechFinding
    recent_news: list[NewsItem] = []
    evidence_notes: list[str] = []
    limitations: list[str] = []
class ICPBreakdown(BaseModel):
    industry_fit: int = Field(ge=0, le=40)
    tech_gap_opportunity: int = Field(ge=0, le=35)
    growth_signals: int = Field(ge=0, le=25)
    total: int = Field(ge=1, le=100)
    rationale: list[str] = []
    top_pain_points: list[str] = []
    recommended_pitch_angle: str
class OutreachDraft(BaseModel):
    cold_email_subject: str
    cold_email_body: str
    follow_up_subject: str
    follow_up_body: str
    linkedin_connection_note: str
    linkedin_dm: str
class ApprovalUpdate(BaseModel):
    status: str
    notes: str = ""
class RegenerateRequest(BaseModel):
    channel: str
    feedback: str = Field(min_length=3, max_length=1000)
