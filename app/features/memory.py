"""Memory: the people Throughline has learned about the client, for a therapist to check.

The list is learned from each transcript when it is added (app/rag/people.py)
and widens search, so a question about "her sister" also searches "Ashley".
Therapists on the care team can correct a role, add someone the model missed,
or forget someone; search uses the corrected list. Edits are stored with who
made them and when, and survive a session being re-learned.
"""

import re

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from app import care, security
from app.features.accounts import _page
from app.features.ask import FormText, _refusal

router = APIRouter()
NAME = re.compile(r"^[A-Za-z][A-Za-z .'\-]{1,39}$")
ROLE = re.compile(r"^[a-z]{2,20}$")
BAD_NAME = (
    "Use a name of 2 to 40 letters (spaces, periods, hyphens and apostrophes are fine)."
)
BAD_ROLE = "Describe who they are in one word, like sister, boss or doctor."


def _memory_page(request, user, status=200, **extra):
    return _page(
        request,
        "memory.html",
        status,
        user=user,
        client=care.CLIENT,
        people=request.app.state.rag.people(include_hidden=True),
        **extra,
    )


@router.get("/memory", include_in_schema=False)
def memory_page(request: Request, saved: str = ""):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    return _memory_page(request, user, saved=saved[:40])


@router.post("/memory", include_in_schema=False)
def memory_change(
    request: Request,
    csrf_token: FormText = "",
    name: FormText = "",
    role: FormText = "",
    action: FormText = "save",
):
    """One form for every change: save a role, add someone, forget or restore."""
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    security.require_csrf(request, csrf_token)
    name, role = " ".join(name.split()), role.strip().lower()
    if not NAME.match(name):
        return _memory_page(request, user, 422, error=BAD_NAME)
    index = request.app.state.rag
    if action == "forget":
        index.edit_person(name, user["username"], hidden=True)
    elif action == "restore":
        index.edit_person(name, user["username"], hidden=False)
    elif action == "save":
        if not ROLE.match(role):
            return _memory_page(request, user, 422, error=BAD_ROLE, draft=name)
        index.edit_person(name, user["username"], role=role, hidden=False)
    else:
        return _memory_page(request, user, 422, error="Unknown change.")
    return RedirectResponse(f"/memory?saved={name}", status_code=303)
