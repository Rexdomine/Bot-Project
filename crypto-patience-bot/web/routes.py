# API endpoints for live tracker, subscription, etc.
from flask import Blueprint
routes = Blueprint('routes', __name__)

@routes.route('/tracker')
def tracker():
    return "Live trade tracker endpoint"
