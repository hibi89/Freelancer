"""Build-time menu profile, not DRM or proof of purchase.

Source execution defaults to all development menus. The generated profile is
part of a development artifact, never obtained from environment variables.
"""
from .scope import ScopeError

try:
    from .build_profile import PROFILE
except ModuleNotFoundError as exc:
    if exc.name != __package__ + '.build_profile':
        raise
    PROFILE = 'DEVELOPMENT'

PROFILES = {
    'DEVELOPMENT': ('STANDARD', 'DELUXE', 'PREMIUM'),
    'STANDARD': ('STANDARD',),
    'DELUXE': ('DELUXE',),
    'PREMIUM': ('STANDARD', 'DELUXE', 'PREMIUM'),
}


def allowed_packages():
    if PROFILE not in PROFILES:
        raise ScopeError('BUILD_PROFILE_INVALID')
    return PROFILES[PROFILE]


def require_package(package):
    if package not in allowed_packages():
        raise ScopeError('PACKAGE_NOT_IN_BUILD_PROFILE')
    return package
