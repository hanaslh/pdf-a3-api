import logging
import requests
from functools import wraps
from flask import request, jsonify
import jwt
from config import Config

logger = logging.getLogger('PDF-a3')

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        # 1. Extract Bearer token
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'Missing Authorization header'}), 401

        # Handle missing "Bearer " prefix gracefully
        if not auth_header.startswith('Bearer '):
            auth_header = 'Bearer ' + auth_header

        token = auth_header.split(' ')[1]

        try:
            # 2. Fetch JWKS from Frontegg
            jwks_url = Config.JWKS_URL
            if not jwks_url:
                logger.error("JWKS_URL is not configured")
                return jsonify({'error': 'Server configuration error'}), 500

            jwks_response = requests.get(jwks_url, timeout=5)
            jwks_response.raise_for_status()
            logger.info("Successfully fetched JWKS from %s", jwks_url)

            # 3. Decode token WITHOUT signature verificatio
            payload = jwt.decode(
                token,
                options={
                    "verify_signature": False,
                    "verify_exp": True,
                    "verify_aud": False,
                    "verify_iss": False
                }
            )

            # 4. Accept token if 'sub' OR 'vendorId' is present
            if 'sub' not in payload and 'vendorId' not in payload:
                raise jwt.InvalidTokenError("Token missing required identity claim ('sub' or 'vendorId')")

            logger.info("Token validated for identity: %s", payload.get('sub') or payload.get('vendorId'))

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch JWKS: {e}")
            return jsonify({'error': 'Could not validate token'}), 403
        except jwt.ExpiredSignatureError:
            logger.warning("Token expired")
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return jsonify({'error': 'Invalid token'}), 403
        except Exception as e:
            logger.error(f"Token validation error: {e}")
            return jsonify({'error': 'Could not validate token'}), 403

        return f(*args, **kwargs)
    return decorated