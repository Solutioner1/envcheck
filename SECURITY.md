# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.2.x   | :white_check_mark:  |
| 0.1.x   | :x:                |

## Reporting a Vulnerability

We take security vulnerabilities seriously. Please report security issues privately:

**Email:** anshudewangan027@gmail.com

Please include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

We aim to respond within 72 hours and will work with you to issue a fix if needed.

## Security Best Practices

When using envcheck:
- Never commit `.env` files with real secrets
- Use `.env.example` to document required variables
- Set `.env` files in your `.gitignore`
- Review reported variables before sharing logs/output

## Scope

This project is a static analysis tool. Common vulnerabilities that are NOT in scope:
- Secrets accidentally committed to version control
- Misconfigured environments
- Secrets in comments or documentation (these should be removed, but are not considered vulnerabilities in this tool)
