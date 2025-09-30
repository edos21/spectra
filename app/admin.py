"""
SQLAdmin configuration for Lumina project.
Provides Django-like admin interface for FastAPI + SQLAlchemy.
"""

from typing import List

from fastapi import Request
from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend

from app.models.account import Account
from app.models.asset import Asset
from app.models.price import Price
from app.models.transaction import Transaction
from app.models.user import User
from app.models.user_account import UserAccount


class AdminAuthBackend(AuthenticationBackend):
    """
    Custom authentication backend for SQLAdmin.
    Integrates with existing JWT authentication.
    """

    async def login(self, request: Request) -> bool:
        # For now, we'll use a simple session-based auth
        # In production, you'd integrate with your JWT system
        form = await request.form()
        username = form.get("username")
        password = form.get("password")

        # Simple hardcoded admin credentials for development
        # TODO: Integrate with your actual user authentication
        if username == "admin" and password == "admin123":
            request.session.update({"authenticated": True, "user": "admin"})
            return True
        return False

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        authenticated = request.session.get("authenticated", False)
        return bool(authenticated)


class AssetAdmin(ModelView, model=Asset):  # type: ignore[call-arg]
    """Admin view for Asset model."""

    column_list = [
        "id",
        "ticker",
        "name",
        "asset_type",
        "classification",
        "currency",
        "source",
        "account_id",
        "created_at",
    ]
    column_searchable_list = ["ticker", "name"]
    column_filters: List[str] = []
    column_sortable_list = ["ticker", "name", "created_at"]
    column_details_exclude_list = ["extra_data"]
    form_excluded_columns = ["created_at", "updated_at"]

    # Customize the form
    form_widget_args = {"ticker": {"style": "width: 200px"}, "name": {"style": "width: 400px"}, "notes": {"rows": 3}}


class UserAdmin(ModelView, model=User):  # type: ignore[call-arg]
    """Admin view for User model."""

    column_list = ["id", "username", "email", "created_at"]
    column_searchable_list = ["username", "email"]
    column_filters: List[str] = []
    column_sortable_list = ["username", "email", "created_at"]
    form_excluded_columns = ["password_hash", "created_at", "updated_at"]

    # Don't show password hash in the form
    form_widget_args = {"username": {"style": "width: 200px"}, "email": {"style": "width: 300px"}}


class AccountAdmin(ModelView, model=Account):  # type: ignore[call-arg]
    """Admin view for Account model."""

    column_list = ["id", "name", "description", "created_at"]
    column_searchable_list = ["name", "description"]
    column_filters: List[str] = []
    column_sortable_list = ["name", "created_at"]
    form_excluded_columns = ["created_at", "updated_at"]


class UserAccountAdmin(ModelView, model=UserAccount):  # type: ignore[call-arg]
    """Admin view for UserAccount relationship model."""

    column_list = ["id", "user_id", "account_id", "role", "is_primary", "created_at"]
    column_filters: List[str] = []
    column_sortable_list = ["role", "is_primary", "created_at"]
    form_excluded_columns = ["created_at"]


class TransactionAdmin(ModelView, model=Transaction):  # type: ignore[call-arg]
    """Admin view for Transaction model."""

    column_list = [
        "id",
        "asset_id",
        "date",
        "type",
        "quantity",
        "price_per_unit",
        "total_amount",
        "currency",
        "created_at",
    ]
    column_searchable_list = ["asset_id"]
    column_filters: List[str] = []
    column_sortable_list = ["date", "total_amount", "created_at"]
    form_excluded_columns = ["created_at", "updated_at"]


class PriceAdmin(ModelView, model=Price):  # type: ignore[call-arg]
    """Admin view for Price model."""

    column_list = ["id", "asset_id", "date", "price_usd", "source", "created_at"]
    column_searchable_list = ["asset_id", "source"]
    column_filters: List[str] = []
    column_sortable_list = ["date", "price_usd", "created_at"]
    form_excluded_columns = ["created_at"]


def create_admin(app, engine):
    """
    Create and configure SQLAdmin instance.

    Args:
        app: FastAPI application instance
        engine: SQLAlchemy engine
    """

    # Create authentication backend
    authentication_backend = AdminAuthBackend(secret_key="your-secret-key-here")

    # Create admin instance
    admin = Admin(
        app=app,
        engine=engine,
        authentication_backend=authentication_backend,
        title="Lumina Admin",
        logo_url="https://raw.githubusercontent.com/aminalaee/sqladmin/main/docs/static/logo.png",
    )

    # Add all views without problematic filters
    admin.add_view(AssetAdmin)
    admin.add_view(UserAdmin)
    admin.add_view(AccountAdmin)
    admin.add_view(UserAccountAdmin)
    admin.add_view(TransactionAdmin)
    admin.add_view(PriceAdmin)

    return admin
