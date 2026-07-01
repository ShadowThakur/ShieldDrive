<div align="center">

# ShieldDrive

**A Secure Zero-Knowledge Cloud Storage Platform with Client-Side Encryption**

ShieldDrive is a secure cloud storage platform that implements Zero-Knowledge Architecture using client-side AES-256-GCM encryption, ensuring that files are encrypted before they leave the user's device.

Files are encrypted in the browser before they ever leave your device. The server stores ciphertext only — it never has access to your plaintext data or your encryption keys.

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](#license)
[![Python](https://img.shields.io/badge/python-3.14-blue.svg)](#technology-stack)
[![Django](https://img.shields.io/badge/django-6.0-092E20.svg)](#technology-stack)

[Features](#features) • [Architecture](#architecture) • [Encryption Workflow](#encryption-workflow) • [Installation](#installation-guide) • [Roadmap](#future-roadmap)

</div>

---

## Table of Contents

- [Project Description](#project-description)
- [Why ShieldDrive?](#why-shielddrive)
- [Problem Statement](#problem-statement)
- [Features](#features)
- [Architecture](#architecture)
- [Encryption Workflow](#encryption-workflow)
- [Security Model](#security-model)
- [Technology Stack](#technology-stack)
- [Folder Structure](#folder-structure)
- [Installation Guide](#installation-guide)
- [Environment Variables](#environment-variables)
- [Screenshots](#screenshots)
- [Future Roadmap](#future-roadmap)
- [Known Limitations](#known-limitations)
- [Contributing](#contributing)
- [License](#license)
- [Author](#author)

---

## Project Description

ShieldDrive is a cloud storage platform built on **Zero-Knowledge Architecture**. Unlike conventional cloud storage services that encrypt files server-side (after upload), ShieldDrive performs all encryption and decryption **client-side, in the browser**, using AES-256-GCM. Plaintext files never leave the user's device, and the server — including its operators — has no means of accessing the original content.

The backend, built with Django, handles authentication, encrypted file storage orchestration, and metadata management, while raw encrypted blobs are persisted in AWS S3.

---

## Why ShieldDrive?

Most cloud storage providers can technically access user data because encryption happens after the file reaches their servers. This is a structural trust problem, not just a policy one — even well-intentioned providers are a single misconfiguration, breach, or subpoena away from exposing plaintext data.

ShieldDrive removes the server from the trust boundary entirely:

- The server **never sees plaintext files**.
- The server **never sees encryption keys**.
- Even with full access to the database and S3 bucket, an attacker (or the provider itself) only obtains ciphertext.

This project was built to demonstrate a practical, working implementation of zero-knowledge principles rather than just describing them conceptually.

---

## Problem Statement

Traditional cloud storage systems typically encrypt data **at rest**, after the file has already reached the provider's infrastructure in plaintext. This means:

- Service providers can theoretically inspect, log, or leak user files.
- A server-side breach exposes plaintext data directly.
- Compliance and privacy guarantees depend entirely on trusting the provider's internal controls.

**ShieldDrive's approach:** encrypt the file on the client before it is ever transmitted. The server's responsibility is reduced to storing and retrieving opaque ciphertext and managing access-controlled metadata — it is architecturally incapable of reading file contents.

---

## Features

### Core Functionality
- User registration with email-based verification flow
- Login and logout with Django session-based authentication
- Password reset via email (Gmail SMTP)
- File upload with client-side encryption prior to transmission
- File download with client-side decryption
- Personal dashboard listing uploaded files and their metadata
- Secure metadata management (filename, size, IV, timestamps) decoupled from file content

### Storage & Infrastructure
- AWS S3 used as the encrypted object storage backend
- Zero-knowledge storage model — server persists ciphertext only
- Environment-variable-based configuration for all secrets and credentials

---

## Architecture

### Overall System Architecture

```mermaid
flowchart TD
    A[Browser] --> B[Client-side Encryption Layer]
    B --> C[Django Backend]
    C --> D[(AWS S3)]
    C --> E[(SQLite - Metadata)]

    style A fill:#1f6feb,stroke:#0d1117,color:#fff
    style B fill:#238636,stroke:#0d1117,color:#fff
    style C fill:#8957e5,stroke:#0d1117,color:#fff
    style D fill:#d29922,stroke:#0d1117,color:#fff
    style E fill:#d29922,stroke:#0d1117,color:#fff
```

The browser performs all cryptographic operations. The Django backend never receives plaintext files — it authenticates requests, manages metadata, and coordinates storage in AWS S3.

---

### Upload Workflow

```mermaid
flowchart TD
    A[User] --> B[Choose File]
    B --> C[Generate AES-256 Key]
    C --> D[Generate Random IV]
    D --> E[Encrypt File using AES-256-GCM]
    E --> F[Upload Ciphertext to Backend]
    F --> G[Store Metadata in Database]
    F --> H[(AWS S3)]

    style A fill:#1f6feb,stroke:#0d1117,color:#fff
    style E fill:#238636,stroke:#0d1117,color:#fff
    style H fill:#d29922,stroke:#0d1117,color:#fff
```

### Download Workflow

```mermaid
flowchart TD
    A[(AWS S3)] --> B[Download Ciphertext]
    B --> C[Decrypt in Browser]
    C --> D[Recover Original File]

    style A fill:#d29922,stroke:#0d1117,color:#fff
    style C fill:#238636,stroke:#0d1117,color:#fff
    style D fill:#1f6feb,stroke:#0d1117,color:#fff
```

---

## Encryption Workflow

ShieldDrive uses **AES-256-GCM**, an authenticated encryption mode that provides both confidentiality and integrity verification.

| Step | Description |
|------|-------------|
| 1. Key Generation | An AES-256 symmetric key is generated in the browser for the encryption operation. |
| 2. IV Generation | A cryptographically random Initialization Vector (IV) is generated for each file to ensure uniqueness. |
| 3. Encryption | The file is encrypted client-side using AES-256-GCM via the Web Crypto API. |
| 4. Transmission | Only the resulting ciphertext (and the IV, which is not secret) is transmitted to the Django backend. |
| 5. Storage | The backend stores the ciphertext in AWS S3 and persists associated metadata in the database. |
| 6. Retrieval | On download, ciphertext is fetched from S3 and decrypted back into the original file entirely within the browser. |

> The server stores ciphertext and the IV. It does not store, transmit, or have access to the encryption key at any point in the workflow.

---

## Security Model

| Layer | Mechanism |
|-------|-----------|
| File Confidentiality | Client-side AES-256-GCM encryption before upload |
| Encryption Uniqueness | Random IV generated per file/upload |
| Authentication | Django's built-in authentication system with secure password hashing |
| Session Security | Django session framework with CSRF protection on all state-changing requests |
| Secret Management | All credentials and keys loaded via environment variables (`python-dotenv`), never hardcoded |
| Object Storage | AWS S3 with access restricted via IAM credentials |
| Transport | HTTPS is required in production to protect ciphertext and metadata in transit |

**Threat model summary:** ShieldDrive assumes the server, database, and object storage layer may be compromised or inspected, and is designed so that such a compromise yields only ciphertext. The primary trust dependency is the integrity of the client-side code delivered to the browser.

---

## Technology Stack

| Category | Technology |
|----------|------------|
| Backend Framework | Django 6.0 |
| Language | Python 3.x |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| Object Storage | AWS S3 |
| Encryption | AES-256-GCM (Web Crypto API, client-side) |
| Email Delivery | Gmail SMTP |
| Configuration | python-dotenv |

---

## Folder Structure

```
ShieldDrive/
├── accounts/
├── core/
├── shielddrive/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Installation Guide

### Prerequisites
- Python 3.x
- pip
- An AWS account with an S3 bucket
- A Gmail account with an App Password (for SMTP)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/ShadowThakur/ShieldDrive.git
cd ShieldDrive

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env with your actual credentials

# 5. Apply database migrations
python manage.py migrate

# 6. Create a superuser (optional, for admin access)
python manage.py createsuperuser

# 7. Run the development server
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`.

---

## Environment Variables

Create a `.env` file in the project root based on `.env.example`:

```env
# Django
SECRET_KEY=your-django-secret-key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

# AWS S3
AWS_ACCESS_KEY_ID=your-aws-access-key
AWS_SECRET_ACCESS_KEY=your-aws-secret-key
AWS_STORAGE_BUCKET_NAME=your-s3-bucket-name
AWS_S3_REGION_NAME=your-aws-region

# Email (Gmail SMTP)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-gmail-app-password
```

> Never commit your `.env` file. It is excluded via `.gitignore` by default.

---

## Project Preview

Screenshots are intentionally omitted from this repository.

The focus of ShieldDrive is its security architecture, client-side encryption workflow, and Zero-Knowledge implementation rather than its user interface.

The application can be run locally by following the installation guide above.

---

## Future Roadmap

- [ ] Two-Factor Authentication (2FA)
- [ ] File sharing via expiring, access-controlled links
- [ ] Chunked upload support for large files
- [ ] Client-side key derivation from user passphrase (PBKDF2/Argon2) instead of per-session key generation
- [ ] Audit logging for file access events
- [ ] Migration from SQLite to PostgreSQL for production deployments
- [ ] Docker Compose setup for local development
- [ ] Automated CI pipeline (linting, tests)

---

## Known Limitations

- SQLite is used for metadata storage, which is suitable for development but not recommended for production/multi-user scale.
- Key management currently relies on client-side session handling; there is no persistent server-independent key recovery mechanism yet — losing the key means losing access to the file.
- No automated test suite is currently included.
- No rate limiting is implemented on authentication endpoints.
- The project has not undergone a formal third-party security audit; it should be treated as a portfolio/learning implementation rather than a production-hardened system.

---

## Contributing

Contributions are welcome. To contribute:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Commit your changes with clear messages
4. Push to your fork and open a Pull Request

Please open an issue first for major changes to discuss the proposed direction.

---

## License

This project is licensed under the **Apache License 2.0**. See the [LICENSE](LICENSE) file for details.

---

## Author

**Shivam Kumar Singh (ShadowThakur)**

Designed and developed as a portfolio project demonstrating secure cloud storage architecture using Zero-Knowledge principles and client-side encryption.

GitHub:
https://github.com/ShadowThakur

LinkedIn:
https://linkedin.com/in/ShadowThakur

Email:
shivamsinghsingh977@gmail.com

