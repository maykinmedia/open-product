import os

from django.utils.translation import gettext_lazy as _

from celery.schedules import crontab
from django_prosemirror.schema import MarkType, NodeType
from maykin_common.health_checks import default_health_check_apps

os.environ["_USE_STRUCTLOG"] = "True"
from maykin_common.branding import ProductDefinition
from maykin_common.config import DocumentationParams, config
from open_api_framework.conf.base import *  # noqa: F403  # pyright: ignore[reportWildcardImportFromLibrary]

# Internationalization
# https://docs.djangoproject.com/en/2.0/topics/i18n/

LANGUAGE_CODE = "nl"

TIME_ZONE = "Europe/Amsterdam"  # note: this *may* affect the output of DRF datetimes

INSTALLED_APPS += [
    "maykin_common",
    # health check + plugins
    *default_health_check_apps,
    "maykin_common.health_checks.celery",
    "capture_tag",
    # 'django.contrib.admindocs',
    # 'django.contrib.humanize',
    # 'django.contrib.sitemaps',
    # External applications.
    # Project applications.
    "rest_framework.authtoken",
    "timeline_logger",
    "parler",
    "django_prosemirror",
    "django_celery_beat",
    "reversion",
    "reversion_compare",
    "openproduct.accounts",
    "openproduct.logging",
    "openproduct.utils",
    "openproduct.producttypen",
    "openproduct.producten",
    "openproduct.locaties",
    "openproduct.urn",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME", default=PROJECT_DIRNAME),
        "USER": config("DB_USER", default=PROJECT_DIRNAME),
        "PASSWORD": config("DB_PASSWORD", default=PROJECT_DIRNAME),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default=5432),
    }
}

MIDDLEWARE.insert(
    MIDDLEWARE.index("django.middleware.common.CommonMiddleware"),
    "openproduct.utils.middleware.APILocaleMiddleware",
)

MIDDLEWARE += [
    "reversion.middleware.RevisionMiddleware",
    "openproduct.utils.middleware.APIVersionHeaderMiddleware",
]

#
# MOZILLA DJANGO OIDC
#

OIDC_DRF_AUTH_BACKEND = "openproduct.utils.oidc_backend.OIDCAuthenticationBackend"

OIDC_CREATE_USER = config(
    "OIDC_CREATE_USER",
    default=True,
    documentation=DocumentationParams(
        help_text="whether the OIDC authorization will create users if the user is unknown in Open Product.",
    ),
)

#
# CELERY
#

# amount of days to keep when the 'Prune timeline logs' task is called.
PRUNE_LOGS_TASK_KEEP_DAYS = 30

CELERY_BROKER_URL = "redis://localhost:6379"  # Redis broker
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
CELERY_BEAT_SCHEDULE = {
    "Update product statussen": {
        "task": "openproduct.producten.tasks.set_product_states",
        "schedule": crontab(minute="0", hour="0"),
    },
    "Prune timeline logs": {
        "task": "openproduct.logging.tasks.prune_logs",
        "schedule": crontab(minute="0", hour="0", day_of_month="1"),
        "args": (PRUNE_LOGS_TASK_KEEP_DAYS,),
    },
}

CELERY_RESULT_EXPIRES = config(
    "CELERY_RESULT_EXPIRES",
    default=3600,
    documentation=DocumentationParams(
        help_text=(
            "How long the results of tasks will be stored in Redis (in seconds),"
            " this can be set to a lower duration to lower memory usage for Redis."
        ),
        group="Celery",
    ),
)

#
# MAYKIN-COMMON health checks
#
MKN_HEALTH_CHECKS_BEAT_LIVENESS_FILE = BASE_DIR / "tmp" / "celery_beat.live"
MKN_HEALTH_CHECKS_WORKER_EVENT_LOOP_LIVENESS_FILE = (
    BASE_DIR / "tmp" / "celery_worker_event_loop.live"
)
MKN_HEALTH_CHECKS_WORKER_READINESS_FILE = BASE_DIR / "tmp" / "celery_worker.ready"

#
# Custom settings
#
SITE_TITLE = "API dashboard"
PROJECT_NAME = "Open Product"
SHOW_ALERT = True

CSRF_FAILURE_VIEW = "maykin_common.views.csrf_failure"
# This setting is used by the csrf_failure view (accounts app).
# You can specify any path that should match the request.path
# Note: the LOGIN_URL Django setting is not used because you could have
# multiple login urls defined.
LOGIN_URLS = [reverse_lazy("admin:login")]

# Default (connection timeout, read timeout) for the requests library (in seconds)
REQUESTS_DEFAULT_TIMEOUT = (10, 30)

##############################
#                            #
# 3RD PARTY LIBRARY SETTINGS #
#                            #
##############################

#
# Django setup configuration
#
SETUP_CONFIGURATION_STEPS = (
    "zgw_consumers.contrib.setup_configuration.steps.ServiceConfigurationStep",
    "notifications_api_common.contrib.setup_configuration.steps.NotificationConfigurationStep",
    "mozilla_django_oidc_db.setup_configuration.steps.AdminOIDCConfigurationStep",
    "openproduct.setup_configuration.steps.UrnMappingConfigsConfigurationStep",
    "openproduct.setup_configuration.steps.DmnConfigsConfigurationStep",
)

#
# Django-Admin-Index
#
ADMIN_INDEX_DISPLAY_DROP_DOWN_MENU_CONDITION_FUNCTION = (
    "maykin_common.django_two_factor_auth.should_display_dropdown_menu"
)

ADMIN_INDEX_SHOW_REMAINING_APPS = False

#
# MAYKIN-COMMON branding
#
MKN_BRANDING_PRODUCT_DEFINITION = ProductDefinition(
    name="Open Product",
    hyperlink="https://github.com/maykinmedia/open-product",
    logo_path="ico/open-product-icon.svg",
)

custom_product_name: str = config(
    "CUSTOM_PRODUCT_NAME",
    default="",
    documentation=DocumentationParams(
        help_text=(
            "Specify the custom product name when redistributing the application, e.g. "
            "as part of your own software suite."
        ),
        group="Branding",
    ),
)
custom_product_url: str = config(
    "CUSTOM_PRODUCT_URL",
    default="",
    documentation=DocumentationParams(
        help_text=(
            "Optional link for the custom product when redistributing the "
            "application. If provided, the product name will be clickable."
        ),
        group="Branding",
    ),
)
custom_product_logo_path: str = config(
    "CUSTOM_PRODUCT_LOGO_PATH",
    default="",
    documentation=DocumentationParams(group="Branding"),
)
custom_product_logo_url: str = config(
    "CUSTOM_PRODUCT_LOGO_URL",
    default="",
    documentation=DocumentationParams(
        help_text=(
            "Optional link for the custom product logo when redistributing the "
            "application. When using externally hosted assets, note that you may "
            "need to tweak the Content-Security-Policy settings."
        ),
        group="Branding",
    ),
)
MKN_BRANDING_DERIVED_PRODUCT_DEFINITION = (
    ProductDefinition(
        name=custom_product_name,
        hyperlink=custom_product_url,
        logo_path=custom_product_logo_path,
        logo_url=custom_product_logo_url,
    )
    if custom_product_name
    else None
)


#
# reversion_compare
#
ADD_REVERSION_ADMIN = True
REVERSION_COMPARE_FOREIGN_OBJECTS_AS_ID = False
REVERSION_COMPARE_IGNORE_NOT_REGISTERED = False

#
# Django rest framework
#
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "openproduct.utils.oidc_drf_middleware.OIDCAuthentication",
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.DjangoModelPermissions",
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_SCHEMA_CLASS": "openproduct.utils.schema.AutoSchema",
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    "DEFAULT_RENDERER_CLASSES": ("rest_framework.renderers.JSONRenderer",),
    "DEFAULT_PAGINATION_CLASS": "openproduct.utils.pagination.Pagination",
    "PAGE_SIZE": 100,
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
    "NON_FIELD_ERRORS_KEY": "model_errors",
    "DEFAULT_FILTER_BACKENDS": ["openproduct.utils.filters.FilterBackend"],
    "EXCEPTION_HANDLER": "vng_api_common.exception_handling.exception_handler",
}

PRODUCTEN_API_VERSION = "1.9.0"
PRODUCTTYPEN_API_VERSION = "1.9.0"

PRODUCTEN_API_MAJOR_VERSION = PRODUCTEN_API_VERSION.split(".")[0]
PRODUCTTYPEN_API_MAJOR_VERSION = PRODUCTTYPEN_API_VERSION.split(".")[0]

#
# SPECTACULAR - OpenAPI schema generation
#

OPENPRODUCT_API_CONTACT_EMAIL = "support@maykin.nl"
OPENPRODUCT_API_CONTACT_NAME = "Maykin"
OPENPRODUCT_API_CONTACT_URL = "https://www.maykin.nl"

SPECTACULAR_SETTINGS = {  # TODO: may need to be expanded.
    "SCHEMA_PATH_PREFIX": "/api/v1",
    "TITLE": "Open Product API",
    "LICENSE": {"name": "EUPL 1.2", "url": "https://opensource.org/licenses/EUPL-1.2"},
    "CONTACT": {
        "email": OPENPRODUCT_API_CONTACT_EMAIL,
        "name": OPENPRODUCT_API_CONTACT_NAME,
        "url": OPENPRODUCT_API_CONTACT_URL,
    },
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
    "SERVE_INCLUDE_SCHEMA": False,
    "POSTPROCESSING_HOOKS": (
        "drf_spectacular.hooks.postprocess_schema_enums",
        "openproduct.utils.spectacular.custom_postprocessing_hook",
        "maykin_common.drf_spectacular.hooks.remove_invalid_url_defaults",
    ),
    "COMPONENT_SPLIT_REQUEST": True,
    "AUTHENTICATION_WHITELIST": [
        "openproduct.utils.oidc_drf_middleware.OIDCAuthentication",
        "rest_framework.authentication.TokenAuthentication",
    ],
    "GET_LIB_DOC_EXCLUDES": "openproduct.utils.spectacular.get_lib_doc_excludes",
}

## PROSEMIRROR

EDITOR = {
    "allowed_node_types": [
        NodeType.PARAGRAPH,
        NodeType.BLOCKQUOTE,
        NodeType.HEADING,
        NodeType.HARD_BREAK,
        NodeType.CODE_BLOCK,
        NodeType.BULLET_LIST,
        NodeType.ORDERED_LIST,
        NodeType.LIST_ITEM,
        NodeType.TABLE,
        NodeType.TABLE_ROW,
        NodeType.TABLE_CELL,
        NodeType.TABLE_HEADER,
    ],
    "allowed_mark_types": [
        MarkType.STRONG,
        MarkType.ITALIC,
        MarkType.LINK,
        MarkType.CODE,
        MarkType.UNDERLINE,
        MarkType.STRIKETHROUGH,
    ],
}

# Subpath (optional)
# This environment variable can be configured during deployment.
SUBPATH = config("SUBPATH", default=None)
if SUBPATH:
    SUBPATH = f"/{SUBPATH.strip('/')}"

LANGUAGES = [
    ("nl", _("Dutch")),
    ("en", _("English")),
]

SITE_ID = None

PARLER_LANGUAGES = {
    None: (
        {
            "code": "nl",
        },
        {
            "code": "en",
        },
    ),
    "default": {
        "fallbacks": ["nl"],
        "hide_untranslated": False,
    },
}

# Parler pickles translated field values into the cache, but the documents returned by
# ProsemirrorModelField hold a schema with local functions and can't be pickled.
PARLER_ENABLE_CACHING = False

FORCE_TRANSLATION_STRINGS = [
    _("A page number within the paginated result set."),
    _("Number of results to return per page."),
]

REQUIRE_URN_URL_MAPPING = config(
    "REQUIRE_URN_URL_MAPPING",
    default=True,
    documentation=DocumentationParams(
        help_text="whether an urn requires an url mapping",
        group="Urns",
    ),
)
REQUIRE_URL_URN_MAPPING = config(
    "REQUIRE_URL_URN_MAPPING",
    default=False,
    documentation=DocumentationParams(
        help_text="whether an url requires an urn mapping",
        group="Urns",
    ),
)

NOTIFICATIONS_DISABLED = config(
    "NOTIFICATIONS_DISABLED",
    default=True,
    documentation=DocumentationParams(
        help_text=(
            "indicates whether or not notifications should be sent to the Notificaties API "
            "for operations on the API endpoints."
        ),
    ),
)

LOG_NOTIFICATIONS_IN_DB = config(
    "LOG_NOTIFICATIONS_IN_DB",
    default=True,
    documentation=DocumentationParams(
        help_text="Indicates whether or not failed notifications/cloud events should be saved to the database"
    ),
)

NOTIFICATION_NUMBER_OF_DAYS_RETAINED = config(
    "NOTIFICATION_NUMBER_OF_DAYS_RETAINED",
    default=60,
    documentation=DocumentationParams(
        help_text="the number of days for which you wish to keep failed notifications/cloud events in the database"
    ),
)

ENABLE_CLOUD_EVENTS = config(
    "ENABLE_CLOUD_EVENTS",
    default=False,
    documentation=DocumentationParams(
        help_text=(
            "**EXPERIMENTAL**: indicates whether CloudEvents should be sent to the "
            "configured Notificaties API endpoint for specific operations via the API."
        ),
    ),
)
NOTIFICATIONS_SOURCE = config(
    "NOTIFICATIONS_SOURCE",
    default="",
    documentation=DocumentationParams(
        help_text=(
            "**EXPERIMENTAL**: the identifier of the application to use as the source in "
            "notifications and CloudEvents."
        )
    ),
)
COMMONGROUND_API_COMMON = {
    "API_EXCEPTION_CAMELIZE": False,
}


JSONSCHEMA_USE_FORMAT_CHECKER = config(
    "JSONSCHEMA_USE_FORMAT_CHECKER",
    default=True,
    documentation=DocumentationParams(
        help_text=("Enable JSON Schema format validation."),
    ),
)
