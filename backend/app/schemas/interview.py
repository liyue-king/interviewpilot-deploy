from typing import Optional, List
from pydantic import BaseModel


# ===================== 面试官人设 =====================
class InterviewerProfileSchema(BaseModel):
    id: str
    name: str
    avatar_url: Optional[str] = None
    style_tag: Optional[str] = None

    class Config:
        from_attributes = True


# ===================== 开始面试 =====================
class StartInterviewRequest(BaseModel):
    position: str
    difficulty: str
    interviewer_type: str
    voice_enabled: Optional[bool] = True


class QuestionSchema(BaseModel):
    id: int
    stem: str
    category: str

    class Config:
        from_attributes = True


class StartInterviewResponse(BaseModel):
    interview_id: int
    status: str
    opening_message: str
    question: Optional[QuestionSchema] = None
    round_number: int
    total_rounds: int


# ===================== 提交回答 =====================
class SubmitAnswerRequest(BaseModel):
    interview_id: int
    question_stem: str
    user_answer: str


class ScoresSchema(BaseModel):
    technical: int
    completeness: int
    expression: int
    practical: int


class SubmitAnswerResponse(BaseModel):
    round_id: int
    scores: ScoresSchema
    total_score: float
    feedback: str
    weak_points: List[str]
    is_complete: bool
    follow_up_question: Optional[str] = None
    is_finished: bool
    next_question: Optional[QuestionSchema] = None
    next_round: int
    total_rounds: int


# ===================== 面试报告 =====================
class RoundDetailSchema(BaseModel):
    round: int
    question: str
    user_answer: Optional[str] = None
    feedback: Optional[str] = None
    scores: Optional[dict] = None
    total_score: Optional[float] = None
    is_follow_up: bool = False


class WeakPointSchema(BaseModel):
    knowledge: str
    description: str
    suggestion: str
    learned: bool = False


class ReportResponse(BaseModel):
    interview_id: int
    position: str
    difficulty: str
    start_time: str
    end_time: Optional[str] = None
    duration_minutes: int
    total_score: float
    summary: str
    radar_data: dict
    round_details: List[RoundDetailSchema]
    weak_points: List[WeakPointSchema]
    share_url: str


# ===================== 历史记录 =====================
class HistoryItemSchema(BaseModel):
    interview_id: int
    position: str
    difficulty: str
    total_score: Optional[float] = None
    start_time: str
    duration_minutes: Optional[int] = None
    status: str


class HistoryListResponse(BaseModel):
    total: int
    page: int
    size: int
    items: List[HistoryItemSchema]


# ===================== 统计数据 =====================
class TrendResponse(BaseModel):
    dates: List[str]
    scores: List[float]


class RadarResponse(BaseModel):
    dimensions: List[str]
    scores: List[float]


class WeaknessCloudItem(BaseModel):
    name: str
    value: int


class WeaknessCloudResponse(BaseModel):
    items: List[WeaknessCloudItem]
