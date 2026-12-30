# Architecture

```
React app (Vercel)  -- JSON over HTTPS -->  FastAPI (Render)  -->  PostgreSQL (Supabase)
                                                 |
                                                 +-->  file storage for resumes
```

## Backend layers

| Layer | Folder | Job |
| --- | --- | --- |
| Routes | `app/api/routes` | Read the request, call a service, return the answer |
| Services | `app/services` | The rules of the product |
| Repositories | `app/repositories` | Database queries, always limited to the signed-in user |
| Models | `app/models` | The tables |

Services know nothing about HTTP, so they can be tested without a web server.
`auth.py` is the one exception: its logic still lives in the route.

## How a job is matched

1. **Read the resume.** PyMuPDF or python-docx extracts the text. The parser finds the sections, skills, years of experience and education.
2. **Read the job description.** The same skill list finds the required and preferred skills.
3. **Compare.** Each factor gets a percentage: required skills, preferred skills, keywords, experience, education, certifications and soft skills.
4. **Score.** The percentages are combined with fixed weights. A factor that the job does not mention is left out, and the other weights are scaled up.
5. **Explain.** The matched skills, missing skills and share of each factor are saved with the score.

The matching uses rules, not a language model. The same input always gives the same score, it costs nothing to run, and every point can be explained. The weak side is wording: a skill that is not in the list is not recognised.

## Security

- Passwords and recovery codes are stored as bcrypt hashes.
- Sign-in uses JWT. "Log out everywhere" and a password change make older tokens invalid.
- Login, sign-up and recovery have rate limits.
- Uploads are checked by extension, file signature and size, and are saved under random names.
- Gmail tokens are encrypted before they are saved.
- In production the app refuses to start with a weak secret key or open CORS settings.

## Demo mode

`/demo` needs no account and no server. `frontend/src/demo/demo.js` answers the API calls in the browser with responses recorded from the real backend, using sample data. It is read-only.
