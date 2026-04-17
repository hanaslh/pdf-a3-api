import base64
import logging
from flask import Blueprint, request, jsonify
from auth import token_required
from a3 import generate_pdfa3, extract_pdfa3


pdfa3_bp = Blueprint('pdfa3', __name__, url_prefix='/pdf-a3')
logger = logging.getLogger('PDF-a3')

def decode_b64_field(data, field_path):
    """ Decode a Base64 field from a nested JSON object"""
    d = data
    for key in field_path:
        if not isinstance(d, dict) or key not in d:
            raise ValueError(f"Missing field: {'.'.join(field_path)}")
        d = d[key]
    if not isinstance(d, str):
        raise ValueError(f"Field {'.'.join(field_path)} must be a string")
    try:
        return base64.b64decode(d)
    except Exception:
        raise ValueError(f"Invalid Base64 in {'.'.join(field_path)}")

@pdfa3_bp.route('/generate', methods=['POST'])
@token_required
def generate():
    """
    Generate a PDF/A-3 document with embedded XML and optional attachments.
    ---
    tags:
      - PDF/A-3
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - pdf
            - xml
          properties:
            pdf:
              type: object
              required:
                - content
              properties:
                content:
                  type: string
                  description: Base64 encoded base PDF
            xml:
              type: object
              required:
                - content
              properties:
                content:
                  type: string
                  description: Base64 encoded XML metadata
            lang:
              type: string
              description: Optional language code (e.g., en-US)
            afrelationship:
              type: string
              description: Optional relationship type (e.g., Source, Data)
            attachments:
              type: array
              items:
                type: object
                properties:
                  content:
                    type: string
                    description: Base64 encoded attachment
                  mimeType:
                    type: string
                    description: Optional MIME type
                  filename:
                    type: string
                    description: Optional filename
    responses:
      200:
        description: Successful generation
        schema:
          type: object
          properties:
            successful:
              type: boolean
            pdfa3:
              type: object
              properties:
                content:
                  type: string
                  description: Base64 encoded PDF/A‑3 document
      400:
        description: Bad request (missing fields or invalid Base64)
      401:
        description: Unauthorized (missing token)
      403:
        description: Forbidden (invalid token)
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request must be JSON'}), 400

    try:
        base_pdf_bytes = decode_b64_field(data, ['pdf', 'content'])
        xml_bytes = decode_b64_field(data, ['xml', 'content'])
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

    # Optional parameters
    lang = data.get('lang')
    afrelationship = data.get('afrelationship')
    attachments_input = data.get('attachments', [])

    # Process attachments
    attachments = []
    for idx, att in enumerate(attachments_input):
        if 'content' not in att:
            return jsonify({'error': f'Attachment {idx} missing content'}), 400
        try:
            content_bytes = base64.b64decode(att['content'])
        except Exception:
            return jsonify({'error': f'Attachment {idx} has invalid Base64'}), 400
        attachments.append({
            'content': content_bytes,
            'mimeType': att.get('mimeType'),
            'filename': att.get('filename')
        })

    # Call A3 module 
    try:
        pdfa3_bytes = generate_pdfa3(
            base_pdf_bytes,
            xml_bytes,
            attachments=attachments if attachments else None,
            lang=lang,
            afrelationship=afrelationship
        )
    except Exception as e:
        logger.error(f"Generation failed: {e}")
        return jsonify({'error': 'PDF/A‑3 generation failed', 'details': str(e)}), 400

    # Encode result and return
    pdfa3_b64 = base64.b64encode(pdfa3_bytes).decode('utf-8')
    return jsonify({
        'successful': True,
        'pdfa3': {'content': pdfa3_b64}
    })

# EXTRACT ENDPOINT
@pdfa3_bp.route('/extract', methods=['POST'])
@token_required
def extract():
    """
    Extract all embedded files from a PDF/A-3 document.
    ---
    tags:
      - PDF/A-3
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - pdfa3
          properties:
            pdfa3:
              type: object
              required:
                - content
              properties:
                content:
                  type: string
                  description: Base64 encoded PDF/A‑3 document
    responses:
      200:
        description: Successful extraction
        schema:
          type: object
          properties:
            successful:
              type: boolean
            attachments:
              type: array
              items:
                type: object
                properties:
                  content:
                    type: string
                    description: Base64 encoded attachment
                  mimeType:
                    type: string
                  filename:
                    type: string
            xml:
              type: object
              properties:
                content:
                  type: string
                  description: Base64 encoded XML
                mimeType:
                  type: string
                filename:
                  type: string
      400:
        description: Bad request (missing or corrupt PDF data)
      401:
        description: Unauthorized (missing token)
      403:
        description: Forbidden (invalid token)
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request must be JSON'}), 400

    # Decode required field
    try:
        pdfa3_bytes = decode_b64_field(data, ['pdfa3', 'content'])
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

    # Call A3 module (placeholder)
    try:
        extracted = extract_pdfa3(pdfa3_bytes)
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        return jsonify({'error': 'Extraction failed', 'details': str(e)}), 400

    # Encode extracted files to Base64
    xml_b64 = base64.b64encode(extracted['xml']).decode('utf-8') if extracted.get('xml') else None
    attachments_out = []
    for att in extracted.get('attachments', []):
        attachments_out.append({
            'content': base64.b64encode(att['content']).decode('utf-8'),
            'mimeType': att.get('mimeType'),
            'filename': att.get('filename')
        })

    return jsonify({
        'successful': True,
        'attachments': attachments_out,
        'xml': {
            'content': xml_b64,
            'mimeType': 'application/xml',
            'filename': 'metadata.xml'   
        }
    })