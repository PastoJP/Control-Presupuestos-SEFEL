"""Certificado privado de la instalación y certificado público para clientes LAN.

El certificado público debe entregarse por un canal confiable (p. ej. USB).
Nunca se comparte la clave privada ni se desactiva la validación TLS.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import ipaddress
import os
import re

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from .secretos import carpeta_privada

ROOT=Path(__file__).resolve().parent.parent


def nombre_certificado(n):
    try:
        return x509.IPAddress(ipaddress.ip_address(n))
    except ValueError:
        if not re.fullmatch(r"[a-zA-Z0-9.-]{1,253}",n) or n.startswith("."):
            raise ValueError("Dirección de servidor inválida.")
        return x509.DNSName(n.lower())


def guardar(ruta, bytes_):
    # Escritura atómica, clave privada dentro de carpeta con ACL restringida.
    temporal=ruta.with_name(ruta.name+".tmp")
    fd=os.open(temporal,os.O_CREAT|os.O_TRUNC|os.O_WRONLY,0o600)
    with os.fdopen(fd,"wb") as archivo:
        archivo.write(bytes_)
        archivo.flush()
        os.fsync(archivo.fileno())
    os.replace(temporal,ruta)


def pem_privada(clave):
    return clave.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,
                               serialization.NoEncryption())


def preparar_certificados(hosts, publico=None):
    privada=carpeta_privada()
    publico=Path(publico or ROOT/"certificado_SEFEL.pem")
    ca_key,ca_cert=privada/"ca.key",privada/"ca.pem"
    server_key,server_cert=privada/"servidor.key",privada/"servidor.pem"
    nombres=[nombre_certificado(x) for x in sorted(set(hosts)|{"localhost","127.0.0.1"})]
    now=datetime.now(timezone.utc)
    if not ca_key.exists() and not ca_cert.exists():
        # La CA identifica exclusivamente esta instalación. No se instala en
        # el almacén de confianza global de Windows.
        clave=rsa.generate_private_key(public_exponent=65537,key_size=3072)
        sujeto=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"CA privada SEFEL")])
        ca=(x509.CertificateBuilder().subject_name(sujeto).issuer_name(sujeto)
            .public_key(clave.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now-timedelta(minutes=5)).not_valid_after(now+timedelta(days=3650))
            .add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True)
            .add_extension(x509.KeyUsage(digital_signature=True,content_commitment=False,key_encipherment=False,
                                         data_encipherment=False,key_agreement=False,key_cert_sign=True,crl_sign=True,
                                         encipher_only=False,decipher_only=False),critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(clave.public_key()),critical=False)
            .sign(clave,hashes.SHA256()))
        guardar(ca_key,pem_privada(clave)); guardar(ca_cert,ca.public_bytes(serialization.Encoding.PEM))
    if not ca_key.is_file() or not ca_cert.is_file():
        raise RuntimeError("Faltan archivos de la identidad TLS. Recupere la carpeta privada; no genere otra CA sobre la existente.")
    ca=x509.load_pem_x509_certificate(ca_cert.read_bytes())
    clave_ca=serialization.load_pem_private_key(ca_key.read_bytes(),password=None)
    if ca.not_valid_after_utc<=now+timedelta(days=30):
        raise RuntimeError("El certificado raíz requiere renovación planificada.")
    renovar=True
    if server_key.exists() and server_cert.exists():
        cert=x509.load_pem_x509_certificate(server_cert.read_bytes())
        san=cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        renovar=set(san)!=set(nombres) or cert.not_valid_after_utc<=now+timedelta(days=30)
    if renovar:
        clave=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        sujeto=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"Servidor SEFEL")])
        cert=(x509.CertificateBuilder().subject_name(sujeto).issuer_name(ca.subject)
              .public_key(clave.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(now-timedelta(minutes=5)).not_valid_after(now+timedelta(days=365))
              .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
              .add_extension(x509.SubjectAlternativeName(nombres),critical=False)
              .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
              .add_extension(x509.KeyUsage(digital_signature=True,content_commitment=False,key_encipherment=True,
                                           data_encipherment=False,key_agreement=False,key_cert_sign=False,
                                           crl_sign=False,encipher_only=False,decipher_only=False),critical=True)
              .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(clave_ca.public_key()),critical=False)
              .sign(clave_ca,hashes.SHA256()))
        guardar(server_key,pem_privada(clave)); guardar(server_cert,cert.public_bytes(serialization.Encoding.PEM))
    # La CA pública es la única pieza requerida por los clientes.
    guardar(publico,ca.public_bytes(serialization.Encoding.PEM))
    return server_cert,server_key,ca_cert
