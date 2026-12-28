#!/usr/bin/env python3
from pathlib import Path
from pypdf import PdfReader
import pikepdf

base = Path('/tmp/v116-build')
cases = [
    ('enc-user-owner.pdf', 'user-pass-123', 'owner-pass-123'),
    ('enc-permissions-only.pdf', '', 'owner-pass-123'),
    ('enc-user-only.pdf', 'simple-pass', None),
]

for filename, user_pw, owner_pw in cases:
    path = base / filename
    print(f'\n=== {filename} ({path.stat().st_size} bytes) ===')
    reader = PdfReader(str(path))
    print('pypdf_is_encrypted:', reader.is_encrypted)
    if reader.is_encrypted:
        result = reader.decrypt(user_pw)
        print('correct_user_decrypt_code:', result)
        if result:
            text = reader.pages[0].extract_text() or ''
            print('extracted_text_contains_source:', 'CONFIDENTIAL TEST PDF' in text)
        wrong = PdfReader(str(path)).decrypt('definitely-wrong-password')
        print('wrong_password_decrypt_code:', wrong)
    with pikepdf.open(str(path), password=user_pw) as pdf:
        enc = pdf.trailer.get('/Encrypt')
        print('encrypt_dict:', {k: str(enc.get(k)) for k in ('/V', '/R', '/Length', '/P') if enc is not None})
        print('allow:', {
            'print_highres': bool(pdf.allow.print_highres),
            'modify_other': bool(pdf.allow.modify_other),
            'extract': bool(pdf.allow.extract),
            'modify_annotation': bool(pdf.allow.modify_annotation),
            'fill_forms': bool(pdf.allow.fill_forms),
            'assemble': bool(pdf.allow.assemble),
        })
    if owner_pw:
        with pikepdf.open(str(path), password=owner_pw) as owner_pdf:
            print('owner_password_open: ok')
