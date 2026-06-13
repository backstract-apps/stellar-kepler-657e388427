from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AdminUsers(BaseModel):
    email: str
    password_hash: str
    created_at_dt: Any


class ReadAdminUsers(BaseModel):
    email: str
    password_hash: str
    created_at_dt: Any
    class Config:
        from_attributes = True


class EmailNotifications(BaseModel):
    waitlist_user_id: int
    notification_type: str
    subject: str
    sent_at_dt: Optional[Any]=None
    status: str
    created_at_dt: Any


class ReadEmailNotifications(BaseModel):
    waitlist_user_id: int
    notification_type: str
    subject: str
    sent_at_dt: Optional[Any]=None
    status: str
    created_at_dt: Any
    class Config:
        from_attributes = True


class QueuePositionHistory(BaseModel):
    waitlist_user_id: int
    previous_position: int
    new_position: int
    change_reason: str
    created_at_dt: Any


class ReadQueuePositionHistory(BaseModel):
    waitlist_user_id: int
    previous_position: int
    new_position: int
    change_reason: str
    created_at_dt: Any
    class Config:
        from_attributes = True


class ReferralEvents(BaseModel):
    referrer_code: str
    referred_user_id: int
    created_at_dt: Any


class ReadReferralEvents(BaseModel):
    referrer_code: str
    referred_user_id: int
    created_at_dt: Any
    class Config:
        from_attributes = True


class ReferralLinkClicks(BaseModel):
    referral_code: str
    ip_address: Optional[str]=None
    user_agent: Optional[str]=None
    converted: int
    created_at_dt: Any


class ReadReferralLinkClicks(BaseModel):
    referral_code: str
    ip_address: Optional[str]=None
    user_agent: Optional[str]=None
    converted: int
    created_at_dt: Any
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class WaitlistUsers(BaseModel):
    email: str
    referral_code: str
    referred_by_code: Optional[str]=None
    referral_count: int
    queue_position: int
    base_position: int
    access_token: str
    last_notified_at_dt: Optional[Any]=None
    created_at_dt: Any


class ReadWaitlistUsers(BaseModel):
    email: str
    referral_code: str
    referred_by_code: Optional[str]=None
    referral_count: int
    queue_position: int
    base_position: int
    access_token: str
    last_notified_at_dt: Optional[Any]=None
    created_at_dt: Any
    class Config:
        from_attributes = True




class PostQueuePositionHistory(BaseModel):
    waitlist_user_id: int = Field(...)
    previous_position: int = Field(...)
    new_position: int = Field(...)
    change_reason: str = Field(..., max_length=64)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutQueuePositionHistoryId(BaseModel):
    id: str = Field(..., max_length=100)
    waitlist_user_id: int = Field(...)
    previous_position: int = Field(...)
    new_position: int = Field(...)
    change_reason: str = Field(..., max_length=64)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostReferralLinkClicks(BaseModel):
    referral_code: str = Field(..., max_length=16)
    ip_address: Optional[str]=None
    user_agent: Optional[str]=None
    converted: int = Field(...)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutReferralLinkClicksId(BaseModel):
    id: str = Field(..., max_length=100)
    referral_code: str = Field(..., max_length=16)
    ip_address: Optional[str]=None
    user_agent: Optional[str]=None
    converted: int = Field(...)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostAdminUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password_hash: str = Field(..., max_length=255)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutAdminUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password_hash: str = Field(..., max_length=255)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostReferralEvents(BaseModel):
    referrer_code: str = Field(..., max_length=16)
    referred_user_id: Union[int, float] = Field(...)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutReferralEventsId(BaseModel):
    id: str = Field(..., max_length=100)
    referrer_code: str = Field(..., max_length=16)
    referred_user_id: Union[int, float] = Field(...)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostWaitlistUsers(BaseModel):
    email: str = Field(..., max_length=255)
    referral_code: str = Field(..., max_length=16)
    referred_by_code: Optional[str]=None
    referral_count: Union[int, float] = Field(...)
    queue_position: Union[int, float] = Field(...)
    base_position: Union[int, float] = Field(...)
    access_token: str = Field(..., max_length=255)
    last_notified_at_dt: Optional[str]=None
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostEmailNotifications(BaseModel):
    waitlist_user_id: Union[int, float] = Field(...)
    notification_type: str = Field(..., max_length=64)
    subject: str = Field(..., max_length=255)
    sent_at_dt: Optional[str]=None
    status: str = Field(..., max_length=32)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutEmailNotificationsId(BaseModel):
    id: str = Field(..., max_length=100)
    waitlist_user_id: Union[int, float] = Field(...)
    notification_type: str = Field(..., max_length=64)
    subject: str = Field(..., max_length=255)
    sent_at_dt: Optional[str]=None
    status: str = Field(..., max_length=32)
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutWaitlistUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    referral_code: str = Field(..., max_length=16)
    referred_by_code: Optional[str]=None
    referral_count: Union[int, float] = Field(...)
    queue_position: Union[int, float] = Field(...)
    base_position: Union[int, float] = Field(...)
    access_token: str = Field(..., max_length=255)
    last_notified_at_dt: Optional[str]=None
    created_at_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetQueuePositionHistoryIdQueryParams(BaseModel):
    """Query parameter validation for get_queue_position_history_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetReferralLinkClicksIdQueryParams(BaseModel):
    """Query parameter validation for get_referral_link_clicks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteReferralLinkClicksIdQueryParams(BaseModel):
    """Query parameter validation for delete_referral_link_clicks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAdminUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_admin_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetReferralEventsIdQueryParams(BaseModel):
    """Query parameter validation for get_referral_events_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetEmailNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for get_email_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWaitlistUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_waitlist_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEmailNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_email_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteReferralEventsIdQueryParams(BaseModel):
    """Query parameter validation for delete_referral_events_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteQueuePositionHistoryIdQueryParams(BaseModel):
    """Query parameter validation for delete_queue_position_history_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWaitlistUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_waitlist_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAdminUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_admin_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
