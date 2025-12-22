# Contributing to AI Assistant

First off, thank you for considering contributing to AI Assistant! 🎉

## 📋 Table of Contents

- [Code of Conduct](#code-of-conduct)
- [How Can I Contribute?](#how-can-i-contribute)
- [Development Setup](#development-setup)
- [Pull Request Process](#pull-request-process)
- [Style Guidelines](#style-guidelines)

## Code of Conduct

This project adheres to a [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## How Can I Contribute?

### 🐛 Reporting Bugs

Before creating a bug report, please check existing issues to avoid duplicates.

**When reporting a bug, include:**
- OS and Python version
- Steps to reproduce
- Expected vs actual behavior
- Relevant logs or screenshots

### 💡 Suggesting Features

Feature requests are welcome! Please provide:
- Clear use case description
- Why this would benefit users
- Possible implementation approach (optional)

### 🔧 Code Contributions

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Development Setup

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### Frontend

```bash
cd frontend
npm install
```

### Running Tests

```bash
# Backend (from backend directory)
pytest

# Frontend (from frontend directory)
npm test
```

## Pull Request Process

1. **Branch naming**: `feature/description`, `fix/description`, `docs/description`

2. **Commit messages**: Follow [Conventional Commits](https://conventionalcommits.org)
   ```
   feat: add voice command support
   fix: resolve audio playback on Android
   docs: update API documentation
   ```

3. **Before submitting**:
   - [ ] Code follows style guidelines
   - [ ] Self-reviewed the changes
   - [ ] Added/updated tests if applicable
   - [ ] Updated documentation if needed

4. **PR description** should include:
   - What changes were made
   - Why they were made
   - How to test them

## Style Guidelines

### Python (Backend)

- Follow [PEP 8](https://pep8.org)
- Use type hints
- Maximum line length: 100 characters
- Use docstrings for functions

```python
def my_function(param: str) -> dict:
    """
    Brief description.
    
    Args:
        param: Description of parameter
        
    Returns:
        Description of return value
    """
    pass
```

### JavaScript/React Native (Frontend)

- Use ES6+ features
- Prefer functional components with hooks
- Use meaningful variable names

### Commit Messages

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

## 🙌 Recognition

Contributors will be recognized in the README. Thank you for helping make AI Assistant better!

---

Questions? Open an issue or reach out to [@SuyeshJadhav](https://github.com/SuyeshJadhav).
