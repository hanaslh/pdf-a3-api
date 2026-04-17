import io
import logging
from pypdf import PdfReader, PdfWriter
from facturx import generate_from_binary, get_xml_from_pdf

logger = logging.getLogger('PDF-a3')

def generate_pdfa3(base_pdf, xml, attachments=None, lang=None, afrelationship=None):
    """
    Generate a PDF/A-3 document:
     If XML is valid Factur-X, use facturx library.
     Otherwise, embed XML as a regular attachment using pypdf.
    """
    xml_str = xml.decode('utf-8')
    pdfa3_bytes = None

    # Using facturx first
    try:
        pdfa3_bytes = generate_from_binary(
            base_pdf,
            xml_str,
            lang=lang,
            afrelationship=afrelationship
        )
        logger.info("Successfully generated PDF/A-3 using facturx")
    except Exception as e:
        logger.warning(f"facturx generation failed: {e}. Falling back to pypdf embedding.")
        # Create a basic PDF/A-3 by copying the base PDF and attaching XML
        reader = PdfReader(io.BytesIO(base_pdf))
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        # Embed the XML as a file attachment
        writer.add_attachment("factur-x.xml", xml)
        output = io.BytesIO()
        writer.write(output)
        pdfa3_bytes = output.getvalue()

    # Add extra attachments if any
    if attachments:
        reader = PdfReader(io.BytesIO(pdfa3_bytes))
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        for att in attachments:
            filename = att.get('filename', 'attachment.bin')
            content = att['content']
            writer.add_attachment(filename, content)
        output = io.BytesIO()
        writer.write(output)
        pdfa3_bytes = output.getvalue()

    return pdfa3_bytes

def extract_pdfa3(pdfa3_bytes):
    """
    Extract all embedded files from a PDF/A-3 document.
    Returns a dictionary with 'xml' and 'attachments' lists.
    """
    reader = PdfReader(io.BytesIO(pdfa3_bytes))
    xml_content = None
    attachments = []

    # Extract the Factur-X XML using the dedicated library function
    try:
        xml_str = get_xml_from_pdf(pdfa3_bytes)
        xml_content = xml_str.encode('utf-8')
    except Exception as e:
        logger.warning(f"Could not extract XML via facturx: {e}")
        # If facturx fails try to find it as a regular attachment

    #  Extract all other attachments using pypdf
    if hasattr(reader, 'attachments') and reader.attachments:
        for name, content_list in reader.attachments.items():
            for content in content_list:
                # Try to identify if this is the XML file we already extracted
                # Common filenames for Factur-X XML
                is_xml_file = (name.lower() in ['factur-x.xml', 'zugferd-invoice.xml', 'metadata.xml'] or
                               name.lower().endswith('.xml'))
                
                if is_xml_file and xml_content is None:
                    # Use this as the XML content if we didn't get it from facturx
                    xml_content = content
                else:
                    # It's a regular attachment
                    attachments.append({
                        'content': content,
                        'filename': name,
                        'mimeType': guess_mime_type(name)  
                    })

    # If wedon't have XML return empty
    if xml_content is None:
        xml_content = b''

    return {
        'xml': xml_content,
        'attachments': attachments
    }

def guess_mime_type(filename):
    """Simple MIME type guessing based on file extension"""
    import mimetypes
    mime_type, _ = mimetypes.guess_type(filename)
    return mime_type or 'application/octet-stream'