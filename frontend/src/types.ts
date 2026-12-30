export type Row = Record<string, unknown>;
export interface Job {
    id: string;
    title: string;
    location: string;
    experience_years: number;
    education: string;
    must_have: string[];
    nice_to_have: string[];
    summary: string;
    resume_weight: number;
    qa_weight: number;
    pass_threshold: number;
    is_active: number | boolean;
}
export interface Application {
    id: string;
    job_id?: string;
    candidate_id?: string;
    interview_score?: number | null;
    title?: string;
    job_title?: string;
    full_name?: string;
    user_id?: string;
    status: string;
    resume_score: number | null;
    qa_score: number | null;
    combined_score: number | null;
    decision: string | null;
    resume_snapshot?: string;
    screening_details?: string;
    application_details?: string | null;
}
export interface Dashboard {
    candidate: {
        name: string;
        username: string;
        email: string;
        phone: string;
        education: string;
        location: string;
        experience_years: number;
    };
    application: Application | null;
    assessment: {
        id: string | null;
        status: string;
        available: boolean;
        deadline_at?: string | null;
        total_questions: number;
        current_question: number;
    } | null;
    interview: {
        id?: string;
        interviewer_name: string;
        score?: number | null;
        date: string;
        time: string;
        status: string;
        meet_url?: string | null;
    } | null;
    result: {
        score: number | null;
        band: string;
        decision: string | null;
    } | null;
}
export interface Question {
    id: string;
    question_number: number;
    question_text: string;
}
export interface Assessment {
    assessment_id: string;
    deadline_at: string;
    current_question: number;
    answered_question_ids: string[];
    time_limit_seconds: number;
    questions: Question[];
}
export interface Interview {
    id: string;
    application_id: string;
    interviewer_username: string;
    scheduled_date: string;
    scheduled_time: string;
    status: string;
    full_name?: string;
    job_title?: string;
    score?: number | null;
    notes?: string;
    recommendation?: string;
    meet_url?: string | null;
}
