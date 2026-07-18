"""Insight Service (Stage 14).

Derives plain-language insights and short, actionable recommendations from the
*already computed* analytics sections. It performs no queries of its own — every
statement is a rule evaluated against the aggregated figures, so an insight can
only appear when the data actually supports it (no guessing). Read-only.

Each insight  -> {id, type, title, message}          (type: positive|neutral|warning)
Each rec      -> {id, title, message, action_label, action_path}
"""

from __future__ import annotations

from typing import Optional


def _abs(value) -> str:
    return str(abs(value))


class InsightService:
    def build(
        self,
        *,
        ats: dict,
        jobs: dict,
        applications: dict,
        emails: dict,
        evidence: Optional[dict] = None,
    ) -> dict:
        evidence = evidence or {}
        return {
            "insights": self._insights(ats, jobs, applications, emails, evidence),
            "recommendations": self._recommendations(ats, jobs, applications, emails),
        }

    # ------------------------------------------------------------------
    # Insights — observations grounded in the figures.
    # ------------------------------------------------------------------
    def _insights(self, ats, jobs, applications, emails, evidence) -> list[dict]:
        out: list[dict] = []

        # ---- ATS ----
        if ats.get("has_data"):
            trend = ats.get("score_trend")
            if trend is not None and trend > 0:
                out.append(_i("ats-up", "positive", "ATS score is improving",
                              f"Your ATS score rose {_abs(trend)} point(s) since the previous analysis."))
            elif trend is not None and trend < 0:
                out.append(_i("ats-down", "warning", "ATS score dropped",
                              f"Your ATS score fell {_abs(trend)} point(s) since the previous analysis."))
            avg = ats.get("average_score")
            if avg is not None and avg >= 85:
                out.append(_i("ats-strong", "positive", "Strong ATS compatibility",
                              f"Your resume averages {avg}% ATS compatibility across {ats['total_analyses']} analysis(es)."))
            elif avg is not None and avg < 70:
                out.append(_i("ats-low", "warning", "ATS score needs work",
                              f"Your average ATS score is {avg}% — below the 70% comfort line."))

        # ---- JD match ----
        if jobs.get("has_data"):
            rec = jobs.get("recommended_jobs", 0)
            if rec > 0:
                out.append(_i("jd-recommended", "positive", "Well-matched jobs available",
                              f"{rec} job(s) match your resume at 80% or higher."))
            avg = jobs.get("average_score")
            if avg is not None and avg < 60:
                out.append(_i("jd-low", "warning", "Most job matches are weak",
                              f"Your average match score is {avg}% — most roles are a weak fit."))

        # ---- Applications ----
        if applications.get("has_data"):
            top = _top_status(applications.get("status_distribution", []))
            if top:
                if top == "Waiting":
                    out.append(_i("app-waiting", "neutral", "Most applications are waiting",
                                  "Most of your applications are currently waiting for a response."))
                else:
                    out.append(_i("app-top-status", "neutral", f"Most applications: {top}",
                                  f"Most of your applications are currently in the '{top}' stage."))
            if evidence.get("higher_match_better_interview"):
                out.append(_i("app-match-interview", "positive", "Higher match, better interviews",
                              "Applications with higher match scores are reaching interviews more often."))
            if applications.get("total", 0) >= 5 and applications.get("response_rate", 0) < 20:
                out.append(_i("app-low-response", "warning", "Low response rate",
                              f"Only {applications['response_rate']}% of your applications have had a response."))

        # ---- Cold email ----
        if emails.get("has_data") and (emails.get("emails_sent", 0) + emails.get("emails_failed", 0)) > 0:
            success = emails.get("success_rate", 0)
            if success >= 90:
                out.append(_i("email-delivered", "positive", "Emails are delivering well",
                              f"{success}% of your outreach emails were delivered successfully."))
            if emails.get("failure_rate", 0) > 20:
                out.append(_i("email-failures", "warning", "High email failure rate",
                              f"{emails['failure_rate']}% of your emails failed to send."))

        if not out:
            out.append(_i("no-insights", "neutral", "Not enough data yet",
                          "Add ATS scans, job matches, applications or email campaigns to unlock insights."))
        return out

    # ------------------------------------------------------------------
    # Recommendations — short next steps, each tied to a real figure.
    # ------------------------------------------------------------------
    def _recommendations(self, ats, jobs, applications, emails) -> list[dict]:
        out: list[dict] = []

        avg_ats = ats.get("average_score")
        if avg_ats is not None and avg_ats < 75:
            out.append(_r("rec-ats", "Improve your ATS score",
                          f"Your average ATS score is {avg_ats}%. Raise it before applying to more roles.",
                          "Run ATS Check", "/ats-checker"))

        if jobs.get("has_data") and jobs.get("recommended_jobs", 0) > 0:
            out.append(_r("rec-high-match", "Prioritise strong matches",
                          f"Focus on the {jobs['recommended_jobs']} job(s) with match scores above 80.",
                          "View Matches", "/jd-matching"))

        if emails.get("emails_failed", 0) > 0:
            out.append(_r("rec-retry", "Retry failed emails",
                          f"{emails['emails_failed']} email(s) failed to send. Retry the campaign.",
                          "Open Campaign", "/cold-emails/campaign"))

        if applications.get("has_data") and applications.get("waiting", 0) > 0 \
                and applications.get("response_rate", 0) < 30:
            out.append(_r("rec-followup", "Follow up on pending applications",
                          f"{applications['waiting']} application(s) are waiting. A follow-up can lift responses.",
                          "View Applications", "/applications"))

        if emails.get("pending_emails", 0) > 0:
            out.append(_r("rec-send", "Continue your outreach",
                          f"{emails['pending_emails']} contact(s) haven't been emailed yet.",
                          "Open Cold Emails", "/cold-emails"))

        if not out:
            out.append(_r("rec-default", "Keep going",
                          "Your metrics look healthy. Stay consistent and keep applying.",
                          None, None))
        return out


def _top_status(distribution: list[dict]) -> Optional[str]:
    ranked = [d for d in distribution if d.get("value", 0) > 0]
    if not ranked:
        return None
    return max(ranked, key=lambda d: d["value"])["label"]


def _i(id_: str, type_: str, title: str, message: str) -> dict:
    return {"id": id_, "type": type_, "title": title, "message": message}


def _r(id_: str, title: str, message: str, action_label, action_path) -> dict:
    return {
        "id": id_, "title": title, "message": message,
        "action_label": action_label, "action_path": action_path,
    }
