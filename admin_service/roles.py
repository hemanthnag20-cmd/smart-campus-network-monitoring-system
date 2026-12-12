ROLES = {
    "admin": {"can_view_dashboard": True, "can_manage_devices": True, "can_view_reports": True},
    "operator": {"can_view_dashboard": True, "can_manage_devices": False, "can_view_reports": True},
    "guest": {"can_view_dashboard": False, "can_manage_devices": False, "can_view_reports": False},
}

USERS = {
    "admin": {"password": "admin123", "role": "admin"},
    "operator": {"password": "operator123", "role": "operator"},
    "guest": {"password": "guest123", "role": "guest"},
}
