"""Paginated team roster endpoints with existing membership and owner policies."""
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from .teams import Teams
from .jetstream_member_pages import (
    member_page, roster_role_page, roster_report, roster_require_member,
    roster_selected_roles,
)
from .jetstream_invite_inventory import pending_invites, invite_expiry_counts, invites_expiring
from .jetstream_team_pages import team_role_page, team_role_counts, team_access_role, team_selected_roles

Role = Literal["owner", "admin", "member"]
Identity = Annotated[int, Field(strict=True, gt=0, lt=2**63)]

class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ids: list[Identity] = Field(min_length=1, max_length=100)

def roster_router(service, current_user):
    if not isinstance(service, Teams) or not callable(current_user):
        raise TypeError("Team service and trusted resolver required")
    router = APIRouter(prefix="/account/team-roster")
    headers = {"Cache-Control": "private, no-store"}

    def uid(user):
        value = user.get("id") if isinstance(user, dict) else None
        if type(value) is not int or not 1 <= value < 2**63:
            raise HTTPException(401, "Authentication required", headers=headers)
        return value

    def run(response, fn):
        response.headers.update(headers)
        try:
            return fn()
        except ValueError:
            raise HTTPException(422, "Invalid roster request", headers=headers) from None
        except LookupError:
            raise HTTPException(404, "Member unavailable", headers=headers) from None
        except HTTPException as exc:
            raise HTTPException(exc.status_code, exc.detail, headers={**(exc.headers or {}), **headers}) from None

    @router.get("/teams")
    def teams(response: Response, roles: list[Role] = Query(["owner", "admin", "member"], max_length=3),
              after: int = Query(0, ge=0, lt=2**63), limit: int = Query(50, ge=1, le=100),
              user=Depends(current_user)):
        return run(response, lambda: team_role_page(service, uid(user), roles=roles, after=after, limit=limit))

    @router.get("/teams/counts")
    def team_counts(response: Response, user=Depends(current_user)):
        return run(response, lambda: team_role_counts(service, uid(user)))

    @router.get("/teams/{team_id}/role")
    def team_role(team_id: int, response: Response, user=Depends(current_user)):
        def read():
            role = team_access_role(service, uid(user), team_id)
            if role is None:
                raise HTTPException(404, "Team unavailable")
            return {"team_id": team_id, "role": role}
        return run(response, read)

    @router.post("/teams/roles")
    def team_roles(data: Selection, response: Response, user=Depends(current_user)):
        return run(response, lambda: {"roles": team_selected_roles(service, uid(user), data.ids)})

    @router.get("/{team_id}/members")
    def members(team_id: int, response: Response, after: int = Query(0, ge=0, lt=2**63),
                limit: int = Query(100, ge=1, le=100), user=Depends(current_user)):
        return run(response, lambda: member_page(service, uid(user), team_id, after=after, limit=limit))

    @router.get("/{team_id}/members/by-role")
    def members_by_role(team_id: int, role: Role, response: Response,
                        after: int = Query(0, ge=0, lt=2**63), limit: int = Query(100, ge=1, le=100),
                        user=Depends(current_user)):
        return run(response, lambda: roster_role_page(service, uid(user), team_id, role=role, after=after, limit=limit))

    @router.get("/{team_id}/members/report")
    def member_report(team_id: int, response: Response, user=Depends(current_user)):
        return run(response, lambda: roster_report(service, uid(user), team_id))

    @router.get("/{team_id}/members/{member_id}/role")
    def member_role(team_id: int, member_id: int, response: Response, user=Depends(current_user)):
        return run(response, lambda: roster_require_member(service, uid(user), team_id, member_id))

    @router.post("/{team_id}/members/roles")
    def member_roles(team_id: int, data: Selection, response: Response, user=Depends(current_user)):
        return run(response, lambda: {"roles": roster_selected_roles(service, uid(user), team_id, data.ids)})

    @router.get("/{team_id}/invitations")
    def invitations(team_id: int, response: Response, after: str | None = Query(None, max_length=254),
                    limit: int = Query(50, ge=1, le=100), user=Depends(current_user)):
        return run(response, lambda: pending_invites(service, uid(user), team_id, after=after, limit=limit))

    @router.get("/{team_id}/invitations/counts")
    def invitation_counts(team_id: int, response: Response, user=Depends(current_user)):
        return run(response, lambda: invite_expiry_counts(service, uid(user), team_id))

    @router.get("/{team_id}/invitations/expiring")
    def expiring(team_id: int, response: Response, within: int = Query(..., ge=1, le=604800),
                 limit: int = Query(100, ge=1, le=100), user=Depends(current_user)):
        return run(response, lambda: invites_expiring(service, uid(user), team_id, within=within, limit=limit))

    return router
