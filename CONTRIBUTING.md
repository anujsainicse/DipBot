# Contributing to DipBot

Thank you for your interest in contributing to DipBot! This document provides guidelines and instructions for contributing to the project.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Git Workflow](#git-workflow)
- [Commit Message Format](#commit-message-format)
- [Pull Request Process](#pull-request-process)
- [Development Setup](#development-setup)
- [Code Review Checklist](#code-review-checklist)
- [Testing Guidelines](#testing-guidelines)
- [Documentation](#documentation)

## Code of Conduct

By participating in this project, you agree to abide by our Code of Conduct:

- Be respectful and inclusive
- Welcome newcomers and help them get started
- Focus on constructive criticism
- Accept feedback gracefully
- Prioritize the project's best interests

## Git Workflow

We follow the Git Flow branching model:

```
main (production)
  ├── develop (integration)
  │   ├── feature/feature-name
  │   ├── feature/another-feature
  │   └── release/1.0.0
  └── hotfix/critical-fix
```

### Branch Types

1. **main**: Production-ready code
   - Protected branch
   - Requires PR reviews and passing CI/CD
   - Only merge from release or hotfix branches

2. **develop**: Integration branch
   - Protected branch
   - Requires PR review
   - Feature branches merge here

3. **feature/\***: Feature development
   - Branch from: `develop`
   - Merge to: `develop`
   - Naming: `feature/short-description`
   - Example: `feature/add-trading-dashboard`

4. **release/\***: Release preparation
   - Branch from: `develop`
   - Merge to: `main` and `develop`
   - Naming: `release/version`
   - Example: `release/1.2.0`

5. **hotfix/\***: Emergency production fixes
   - Branch from: `main`
   - Merge to: `main` and `develop`
   - Naming: `hotfix/short-description`
   - Example: `hotfix/fix-order-execution`

### Workflow Steps

1. **Start a new feature**:
   ```bash
   git checkout develop
   git pull origin develop
   git checkout -b feature/your-feature-name
   ```

2. **Work on your feature**:
   ```bash
   # Make changes
   git add .
   git commit -m "feat: add new feature"
   git push origin feature/your-feature-name
   ```

3. **Create a Pull Request**:
   - Go to GitHub
   - Create PR from your feature branch to develop
   - Fill out the PR template
   - Request reviews

4. **After PR approval and merge**:
   ```bash
   git checkout develop
   git pull origin develop
   git branch -d feature/your-feature-name
   ```

## Commit Message Format

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

### Format
```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- **feat**: New feature
- **fix**: Bug fix
- **docs**: Documentation changes
- **style**: Code style changes (formatting, semicolons, etc.)
- **refactor**: Code refactoring without changing functionality
- **perf**: Performance improvements
- **test**: Adding or updating tests
- **build**: Build system or dependency changes
- **ci**: CI/CD configuration changes
- **chore**: Other changes (maintenance, etc.)
- **revert**: Reverting a previous commit

### Examples

```bash
# Feature
feat(auth): implement JWT authentication

# Bug fix
fix(trading): resolve order execution timeout

# Documentation
docs: update API documentation

# With scope and body
feat(dashboard): add real-time price charts

Implemented WebSocket connection for live price updates.
Added TradingView charts integration.

Closes #123
```

### Rules

1. Use present tense ("add" not "added")
2. Use imperative mood ("move" not "moves")
3. First line max 72 characters
4. Reference issues and PRs in the footer
5. Breaking changes must be indicated with `BREAKING CHANGE:` in footer

## Pull Request Process

### Before Creating a PR

1. **Update your branch**:
   ```bash
   git checkout develop
   git pull origin develop
   git checkout your-branch
   git rebase develop
   ```

2. **Run tests locally**:
   ```bash
   make test
   ```

3. **Check code quality**:
   ```bash
   make lint
   ```

### PR Template

When creating a PR, use this template:

```markdown
## Description
Brief description of what this PR does.

## Type of Change
- [ ] Bug fix (non-breaking change)
- [ ] New feature (non-breaking change)
- [ ] Breaking change
- [ ] Documentation update

## Changes Made
- List specific changes
- Include relevant details

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing completed

## Screenshots (if applicable)
Add screenshots for UI changes

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex code
- [ ] Documentation updated
- [ ] No new warnings generated
- [ ] Tests added/updated
- [ ] All tests passing
- [ ] Ready for review

## Related Issues
Closes #(issue number)
```

### PR Review Process

1. Create PR with descriptive title
2. Fill out PR template completely
3. Ensure CI/CD checks pass
4. Request review from maintainers
5. Address review feedback
6. Maintainer merges after approval

## Development Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker and Docker Compose
- Git

### Quick Start

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/DipBot.git
   cd DipBot
   ```

2. **Run setup script**:
   ```bash
   ./setup-git.sh
   ```

3. **Set up environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Install dependencies and start**:
   ```bash
   make setup
   make dev
   ```

### Development Commands

```bash
# Start development environment
make dev

# Run tests
make test

# Run linters
make lint

# View logs
make logs

# Clean everything
make clean
```

## Code Review Checklist

### For Authors

Before requesting review:

- [ ] Code compiles without warnings
- [ ] All tests pass
- [ ] Code follows project style guide
- [ ] No debugging code left
- [ ] Documentation updated
- [ ] Commits are logical and atomic
- [ ] PR description is complete

### For Reviewers

When reviewing:

- [ ] **Functionality**: Does the code do what it's supposed to?
- [ ] **Design**: Is the code well-structured and maintainable?
- [ ] **Complexity**: Can the code be simplified?
- [ ] **Tests**: Are there adequate tests?
- [ ] **Naming**: Are names clear and consistent?
- [ ] **Comments**: Is complex logic documented?
- [ ] **Error Handling**: Are errors handled properly?
- [ ] **Security**: Are there any security concerns?
- [ ] **Performance**: Are there any performance issues?
- [ ] **Dependencies**: Are new dependencies necessary?

### Review Comments

- Be constructive and specific
- Suggest improvements, don't just criticize
- Praise good code
- Ask questions if something is unclear
- Use GitHub's suggestion feature for small changes

## Testing Guidelines

### Test Structure

```
backend/tests/
  ├── unit/           # Unit tests
  ├── integration/    # Integration tests
  └── fixtures/       # Test fixtures

frontend/src/
  ├── __tests__/      # Test files
  └── __mocks__/      # Mock files
```

### Writing Tests

1. **Unit Tests**: Test individual functions/components
2. **Integration Tests**: Test component interactions
3. **E2E Tests**: Test complete user workflows

### Test Requirements

- Minimum 80% code coverage
- All new features must have tests
- Bug fixes should include regression tests
- Tests must be deterministic
- Use meaningful test descriptions

### Running Tests

```bash
# All tests
make test

# Backend tests only
make test-backend

# Frontend tests only
make test-frontend

# With coverage
make test-coverage
```

## Documentation

### Code Documentation

- **Python**: Use docstrings (Google style)
  ```python
  def calculate_roi(investment: float, returns: float) -> float:
      """Calculate return on investment.
      
      Args:
          investment: Initial investment amount
          returns: Total returns
          
      Returns:
          ROI as a percentage
      """
  ```

- **TypeScript**: Use JSDoc comments
  ```typescript
  /**
   * Calculate return on investment
   * @param investment - Initial investment amount
   * @param returns - Total returns
   * @returns ROI as a percentage
   */
  ```

### API Documentation

- Update OpenAPI/Swagger specs
- Include request/response examples
- Document error responses
- Keep Postman collection updated

### README Updates

Update README.md when:
- Adding new features
- Changing setup process
- Modifying dependencies
- Updating configuration

## Getting Help

- 📖 Check the [documentation](docs/)
- 💬 Ask in [Discussions](https://github.com/yourusername/DipBot/discussions)
- 🐛 Report bugs in [Issues](https://github.com/yourusername/DipBot/issues)
- 📧 Contact maintainers: team@dipbot.com

## Recognition

Contributors will be recognized in:
- README.md contributors section
- Release notes
- Project documentation

Thank you for contributing to DipBot! 🚀
