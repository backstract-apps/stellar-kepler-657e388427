from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """wM6IaMaLQy_BRURPCCQFI1y5YkCGeLm0RUiLRw0PGFo="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_email_notifications(
    request: Request,
    db: Session,
):

    query = db.query(models.EmailNotifications)

    email_notifications_all = query.all()
    email_notifications_all = (
        [new_data.to_dict() for new_data in email_notifications_all]
        if email_notifications_all
        else email_notifications_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_notifications_all": email_notifications_all},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJzaHlhbXN1bmRhcjk0NzMyMjk5QGdtYWlsLmNvbSIsICJ1c2VyX2lkIjogImVjNTVjNjRiZGEwODQ4OGM4NTQ2YzJkNmY5Njk3N2JjIiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMDEiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogImVjNTVjNjRiZGEwODQ4OGM4NTQ2YzJkNmY5Njk3N2JjIiwgInNpZ251cF9xdWVzdGlvbiI6IDAsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzgxOTY3NTQ1LCAiZXhwaXJ5X3RpbWUiOiAxNzgxOTY3NTQ1fUsvREwdY0KQ-yiyuvBI-U4LlK4SqzYOO3hx6_LY0nI5caIg73qadfVtbGHpmREpFAuhh_EKYTHo6Tjy7_FQEQk",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_5afdbe4bfe8646a8b81c65818010ec34",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """wM6IaMaLQy_BRURPCCQFI1y5YkCGeLm0RUiLRw0PGFo=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def get_queue_position_history(
    request: Request,
    db: Session,
):

    query = db.query(models.QueuePositionHistory)

    queue_position_history_all = query.all()
    queue_position_history_all = (
        [new_data.to_dict() for new_data in queue_position_history_all]
        if queue_position_history_all
        else queue_position_history_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"queue_position_history_all": queue_position_history_all},
    }
    return res


async def get_queue_position_history_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.QueuePositionHistory)
    query = query.filter(and_(models.QueuePositionHistory.id == id))

    queue_position_history_one = query.first()

    queue_position_history_one = (
        (
            queue_position_history_one.to_dict()
            if hasattr(queue_position_history_one, "to_dict")
            else vars(queue_position_history_one)
        )
        if queue_position_history_one
        else queue_position_history_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"queue_position_history_one": queue_position_history_one},
    }
    return res


async def post_queue_position_history(
    request: Request,
    db: Session,
    raw_data: schemas.PostQueuePositionHistory,
):
    waitlist_user_id: Union[int, float] = raw_data.waitlist_user_id
    previous_position: Union[int, float] = raw_data.previous_position
    new_position: Union[int, float] = raw_data.new_position
    change_reason: str = raw_data.change_reason
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "new_position": new_position,
        "change_reason": change_reason,
        "created_at_dt": created_at_dt,
        "waitlist_user_id": waitlist_user_id,
        "previous_position": previous_position,
    }
    new_queue_position_history = models.QueuePositionHistory(**record_to_be_added)
    db.add(new_queue_position_history)
    db.commit()
    db.refresh(new_queue_position_history)
    queue_position_history_inserted_record = new_queue_position_history.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "queue_position_history_inserted_record": queue_position_history_inserted_record
        },
    }
    return res


async def put_queue_position_history_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutQueuePositionHistoryId,
):
    id: str = raw_data.id
    waitlist_user_id: Union[int, float] = raw_data.waitlist_user_id
    previous_position: Union[int, float] = raw_data.previous_position
    new_position: Union[int, float] = raw_data.new_position
    change_reason: str = raw_data.change_reason
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.QueuePositionHistory)
    query = query.filter(and_(models.QueuePositionHistory.id == id))
    queue_position_history_edited_record = query.first()

    if queue_position_history_edited_record:
        for key, value in {
            "id": id,
            "new_position": new_position,
            "change_reason": change_reason,
            "created_at_dt": created_at_dt,
            "waitlist_user_id": waitlist_user_id,
            "previous_position": previous_position,
        }.items():
            setattr(queue_position_history_edited_record, key, value)

        db.commit()

        db.refresh(queue_position_history_edited_record)

        queue_position_history_edited_record = (
            queue_position_history_edited_record.to_dict()
            if hasattr(queue_position_history_edited_record, "to_dict")
            else vars(queue_position_history_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "queue_position_history_edited_record": queue_position_history_edited_record
        },
    }
    return res


async def get_referral_link_clicks(
    request: Request,
    db: Session,
):

    query = db.query(models.ReferralLinkClicks)

    referral_link_clicks_all = query.all()
    referral_link_clicks_all = (
        [new_data.to_dict() for new_data in referral_link_clicks_all]
        if referral_link_clicks_all
        else referral_link_clicks_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_link_clicks_all": referral_link_clicks_all},
    }
    return res


async def get_referral_link_clicks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ReferralLinkClicks)
    query = query.filter(and_(models.ReferralLinkClicks.id == id))

    referral_link_clicks_one = query.first()

    referral_link_clicks_one = (
        (
            referral_link_clicks_one.to_dict()
            if hasattr(referral_link_clicks_one, "to_dict")
            else vars(referral_link_clicks_one)
        )
        if referral_link_clicks_one
        else referral_link_clicks_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_link_clicks_one": referral_link_clicks_one},
    }
    return res


async def post_referral_link_clicks(
    request: Request,
    db: Session,
    raw_data: schemas.PostReferralLinkClicks,
):
    referral_code: str = raw_data.referral_code
    ip_address: str = raw_data.ip_address
    user_agent: str = raw_data.user_agent
    converted: Union[int, float] = raw_data.converted
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "converted": converted,
        "ip_address": ip_address,
        "user_agent": user_agent,
        "created_at_dt": created_at_dt,
        "referral_code": referral_code,
    }
    new_referral_link_clicks = models.ReferralLinkClicks(**record_to_be_added)
    db.add(new_referral_link_clicks)
    db.commit()
    db.refresh(new_referral_link_clicks)
    referral_link_clicks_inserted_record = new_referral_link_clicks.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "referral_link_clicks_inserted_record": referral_link_clicks_inserted_record
        },
    }
    return res


async def put_referral_link_clicks_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutReferralLinkClicksId,
):
    id: str = raw_data.id
    referral_code: str = raw_data.referral_code
    ip_address: str = raw_data.ip_address
    user_agent: str = raw_data.user_agent
    converted: Union[int, float] = raw_data.converted
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.ReferralLinkClicks)
    query = query.filter(and_(models.ReferralLinkClicks.id == id))
    referral_link_clicks_edited_record = query.first()

    if referral_link_clicks_edited_record:
        for key, value in {
            "id": id,
            "converted": converted,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "created_at_dt": created_at_dt,
            "referral_code": referral_code,
        }.items():
            setattr(referral_link_clicks_edited_record, key, value)

        db.commit()

        db.refresh(referral_link_clicks_edited_record)

        referral_link_clicks_edited_record = (
            referral_link_clicks_edited_record.to_dict()
            if hasattr(referral_link_clicks_edited_record, "to_dict")
            else vars(referral_link_clicks_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "referral_link_clicks_edited_record": referral_link_clicks_edited_record
        },
    }
    return res


async def delete_referral_link_clicks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ReferralLinkClicks)
    query = query.filter(and_(models.ReferralLinkClicks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        referral_link_clicks_deleted = record_to_delete.to_dict()
    else:
        referral_link_clicks_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_link_clicks_deleted": referral_link_clicks_deleted},
    }
    return res


async def get_admin_users(
    request: Request,
    db: Session,
):

    query = db.query(models.AdminUsers)

    admin_users_all = query.all()
    admin_users_all = (
        [new_data.to_dict() for new_data in admin_users_all]
        if admin_users_all
        else admin_users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_all": admin_users_all},
    }
    return res


async def get_admin_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminUsers)
    query = query.filter(and_(models.AdminUsers.id == id))

    admin_users_one = query.first()

    admin_users_one = (
        (
            admin_users_one.to_dict()
            if hasattr(admin_users_one, "to_dict")
            else vars(admin_users_one)
        )
        if admin_users_one
        else admin_users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_one": admin_users_one},
    }
    return res


async def post_admin_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostAdminUsers,
):
    email: str = raw_data.email
    password_hash: str = raw_data.password_hash
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "created_at_dt": created_at_dt,
        "password_hash": password_hash,
    }
    new_admin_users = models.AdminUsers(**record_to_be_added)
    db.add(new_admin_users)
    db.commit()
    db.refresh(new_admin_users)
    admin_users_inserted_record = new_admin_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_inserted_record": admin_users_inserted_record},
    }
    return res


async def put_admin_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAdminUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password_hash: str = raw_data.password_hash
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AdminUsers)
    query = query.filter(and_(models.AdminUsers.id == id))
    admin_users_edited_record = query.first()

    if admin_users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "created_at_dt": created_at_dt,
            "password_hash": password_hash,
        }.items():
            setattr(admin_users_edited_record, key, value)

        db.commit()

        db.refresh(admin_users_edited_record)

        admin_users_edited_record = (
            admin_users_edited_record.to_dict()
            if hasattr(admin_users_edited_record, "to_dict")
            else vars(admin_users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_edited_record": admin_users_edited_record},
    }
    return res


async def get_referral_events(
    request: Request,
    db: Session,
):

    query = db.query(models.ReferralEvents)

    referral_events_all = query.all()
    referral_events_all = (
        [new_data.to_dict() for new_data in referral_events_all]
        if referral_events_all
        else referral_events_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_all": referral_events_all},
    }
    return res


async def get_referral_events_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ReferralEvents)
    query = query.filter(and_(models.ReferralEvents.id == id))

    referral_events_one = query.first()

    referral_events_one = (
        (
            referral_events_one.to_dict()
            if hasattr(referral_events_one, "to_dict")
            else vars(referral_events_one)
        )
        if referral_events_one
        else referral_events_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_one": referral_events_one},
    }
    return res


async def post_referral_events(
    request: Request,
    db: Session,
    raw_data: schemas.PostReferralEvents,
):
    referrer_code: str = raw_data.referrer_code
    referred_user_id: Union[int, float] = raw_data.referred_user_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "created_at_dt": created_at_dt,
        "referrer_code": referrer_code,
        "referred_user_id": referred_user_id,
    }
    new_referral_events = models.ReferralEvents(**record_to_be_added)
    db.add(new_referral_events)
    db.commit()
    db.refresh(new_referral_events)
    referral_events_inserted_record = new_referral_events.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_inserted_record": referral_events_inserted_record},
    }
    return res


async def put_referral_events_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutReferralEventsId,
):
    id: str = raw_data.id
    referrer_code: str = raw_data.referrer_code
    referred_user_id: Union[int, float] = raw_data.referred_user_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.ReferralEvents)
    query = query.filter(and_(models.ReferralEvents.id == id))
    referral_events_edited_record = query.first()

    if referral_events_edited_record:
        for key, value in {
            "id": id,
            "created_at_dt": created_at_dt,
            "referrer_code": referrer_code,
            "referred_user_id": referred_user_id,
        }.items():
            setattr(referral_events_edited_record, key, value)

        db.commit()

        db.refresh(referral_events_edited_record)

        referral_events_edited_record = (
            referral_events_edited_record.to_dict()
            if hasattr(referral_events_edited_record, "to_dict")
            else vars(referral_events_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_edited_record": referral_events_edited_record},
    }
    return res


async def get_email_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EmailNotifications)
    query = query.filter(and_(models.EmailNotifications.id == id))

    email_notifications_one = query.first()

    email_notifications_one = (
        (
            email_notifications_one.to_dict()
            if hasattr(email_notifications_one, "to_dict")
            else vars(email_notifications_one)
        )
        if email_notifications_one
        else email_notifications_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_notifications_one": email_notifications_one},
    }
    return res


async def get_waitlist_users(
    request: Request,
    db: Session,
):

    query = db.query(models.WaitlistUsers)

    waitlist_users_all = query.all()
    waitlist_users_all = (
        [new_data.to_dict() for new_data in waitlist_users_all]
        if waitlist_users_all
        else waitlist_users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_users_all": waitlist_users_all},
    }
    return res


async def get_waitlist_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WaitlistUsers)
    query = query.filter(and_(models.WaitlistUsers.id == id))

    waitlist_users_one = query.first()

    waitlist_users_one = (
        (
            waitlist_users_one.to_dict()
            if hasattr(waitlist_users_one, "to_dict")
            else vars(waitlist_users_one)
        )
        if waitlist_users_one
        else waitlist_users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_users_one": waitlist_users_one},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_waitlist_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostWaitlistUsers,
):
    email: str = raw_data.email
    referral_code: str = raw_data.referral_code
    referred_by_code: str = raw_data.referred_by_code
    referral_count: Union[int, float] = raw_data.referral_count
    queue_position: Union[int, float] = raw_data.queue_position
    base_position: Union[int, float] = raw_data.base_position
    access_token: str = raw_data.access_token
    last_notified_at_dt: str = convert_to_datetime(raw_data.last_notified_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "access_token": access_token,
        "base_position": base_position,
        "created_at_dt": created_at_dt,
        "referral_code": referral_code,
        "queue_position": queue_position,
        "referral_count": referral_count,
        "referred_by_code": referred_by_code,
        "last_notified_at_dt": last_notified_at_dt,
    }
    new_waitlist_users = models.WaitlistUsers(**record_to_be_added)
    db.add(new_waitlist_users)
    db.commit()
    db.refresh(new_waitlist_users)
    waitlist_users_inserted_record = new_waitlist_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_users_inserted_record": waitlist_users_inserted_record},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_email_notifications(
    request: Request,
    db: Session,
    raw_data: schemas.PostEmailNotifications,
):
    waitlist_user_id: Union[int, float] = raw_data.waitlist_user_id
    notification_type: str = raw_data.notification_type
    subject: str = raw_data.subject
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "status": status,
        "subject": subject,
        "sent_at_dt": sent_at_dt,
        "created_at_dt": created_at_dt,
        "waitlist_user_id": waitlist_user_id,
        "notification_type": notification_type,
    }
    new_email_notifications = models.EmailNotifications(**record_to_be_added)
    db.add(new_email_notifications)
    db.commit()
    db.refresh(new_email_notifications)
    email_notifications_inserted_record = new_email_notifications.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "email_notifications_inserted_record": email_notifications_inserted_record
        },
    }
    return res


async def put_email_notifications_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEmailNotificationsId,
):
    id: str = raw_data.id
    waitlist_user_id: Union[int, float] = raw_data.waitlist_user_id
    notification_type: str = raw_data.notification_type
    subject: str = raw_data.subject
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.EmailNotifications)
    query = query.filter(and_(models.EmailNotifications.id == id))
    email_notifications_edited_record = query.first()

    if email_notifications_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "subject": subject,
            "sent_at_dt": sent_at_dt,
            "created_at_dt": created_at_dt,
            "waitlist_user_id": waitlist_user_id,
            "notification_type": notification_type,
        }.items():
            setattr(email_notifications_edited_record, key, value)

        db.commit()

        db.refresh(email_notifications_edited_record)

        email_notifications_edited_record = (
            email_notifications_edited_record.to_dict()
            if hasattr(email_notifications_edited_record, "to_dict")
            else vars(email_notifications_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "email_notifications_edited_record": email_notifications_edited_record
        },
    }
    return res


async def delete_email_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EmailNotifications)
    query = query.filter(and_(models.EmailNotifications.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        email_notifications_deleted = record_to_delete.to_dict()
    else:
        email_notifications_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_notifications_deleted": email_notifications_deleted},
    }
    return res


async def delete_referral_events_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ReferralEvents)
    query = query.filter(and_(models.ReferralEvents.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        referral_events_deleted = record_to_delete.to_dict()
    else:
        referral_events_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_deleted": referral_events_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """wM6IaMaLQy_BRURPCCQFI1y5YkCGeLm0RUiLRw0PGFo="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def delete_queue_position_history_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.QueuePositionHistory)
    query = query.filter(and_(models.QueuePositionHistory.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        queue_position_history_deleted = record_to_delete.to_dict()
    else:
        queue_position_history_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"queue_position_history_deleted": queue_position_history_deleted},
    }
    return res


async def put_waitlist_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWaitlistUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    referral_code: str = raw_data.referral_code
    referred_by_code: str = raw_data.referred_by_code
    referral_count: Union[int, float] = raw_data.referral_count
    queue_position: Union[int, float] = raw_data.queue_position
    base_position: Union[int, float] = raw_data.base_position
    access_token: str = raw_data.access_token
    last_notified_at_dt: str = convert_to_datetime(raw_data.last_notified_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.WaitlistUsers)
    query = query.filter(and_(models.WaitlistUsers.id == id))
    waitlist_users_edited_record = query.first()

    if waitlist_users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "access_token": access_token,
            "base_position": base_position,
            "created_at_dt": created_at_dt,
            "referral_code": referral_code,
            "queue_position": queue_position,
            "referral_count": referral_count,
            "referred_by_code": referred_by_code,
            "last_notified_at_dt": last_notified_at_dt,
        }.items():
            setattr(waitlist_users_edited_record, key, value)

        db.commit()

        db.refresh(waitlist_users_edited_record)

        waitlist_users_edited_record = (
            waitlist_users_edited_record.to_dict()
            if hasattr(waitlist_users_edited_record, "to_dict")
            else vars(waitlist_users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_users_edited_record": waitlist_users_edited_record},
    }
    return res


async def delete_waitlist_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WaitlistUsers)
    query = query.filter(and_(models.WaitlistUsers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        waitlist_users_deleted = record_to_delete.to_dict()
    else:
        waitlist_users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_users_deleted": waitlist_users_deleted},
    }
    return res


async def delete_admin_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminUsers)
    query = query.filter(and_(models.AdminUsers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        admin_users_deleted = record_to_delete.to_dict()
    else:
        admin_users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_deleted": admin_users_deleted},
    }
    return res
