import fs from 'node:fs';
import { encryptPDF } from '@pdfsmaller/pdf-encrypt';

const srcPath = '/tmp/pdf-encrypt-check/sample-text.pdf';
const src = fs.readFileSync(srcPath);

const commonPerms = {
  algorithm: 'AES-256',
  allowPrinting: true,
  allowModifying: false,
  allowCopying: false,
  allowAnnotating: false,
  allowFillingForms: false,
  allowExtraction: false,
  allowAssembly: false,
  allowHighQualityPrint: true,
};

const encUserOwner = await encryptPDF(new Uint8Array(src), 'user-pass-123', {
  ...commonPerms,
  ownerPassword: 'owner-pass-123',
});
fs.writeFileSync('/tmp/v116-build/enc-user-owner.pdf', encUserOwner);

const encPermOnly = await encryptPDF(new Uint8Array(src), '', {
  ...commonPerms,
  ownerPassword: 'owner-pass-123',
});
fs.writeFileSync('/tmp/v116-build/enc-permissions-only.pdf', encPermOnly);

const encUserOnly = await encryptPDF(new Uint8Array(src), 'simple-pass');
fs.writeFileSync('/tmp/v116-build/enc-user-only.pdf', encUserOnly);

console.log(JSON.stringify({
  userOwnerBytes: encUserOwner.length,
  permOnlyBytes: encPermOnly.length,
  userOnlyBytes: encUserOnly.length,
}, null, 2));
