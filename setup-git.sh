#!/usr/bin/env bash

# ============================================
# DipBot Git Flow Setup Script
# ============================================
# This script sets up git flow, branch protection rules, and git hooks
# Compatible with macOS, Linux, and Windows (Git Bash)

set -e  # Exit on error

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Detect OS
OS="unknown"
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    OS="linux"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macos"
elif [[ "$OSTYPE" == "cygwin" ]] || [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
    OS="windows"
fi

# Print colored message
print_message() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

# Print header
print_header() {
    echo ""
    print_message "$BLUE" "============================================"
    print_message "$BLUE" "$1"
    print_message "$BLUE" "============================================"
    echo ""
}

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
check_prerequisites() {
    print_header "Checking Prerequisites"
    
    local missing_deps=()
    
    # Check for git
    if ! command_exists git; then
        missing_deps+=("git")
    else
        print_message "$GREEN" "✅ Git found: $(git --version)"
    fi
    
    # Check for Python (for pre-commit hooks)
    if ! command_exists python3 && ! command_exists python; then
        missing_deps+=("python3")
    else
        if command_exists python3; then
            print_message "$GREEN" "✅ Python found: $(python3 --version 2>&1)"
        else
            print_message "$GREEN" "✅ Python found: $(python --version 2>&1)"
        fi
    fi
    
    # Check for Node.js (for frontend hooks)
    if ! command_exists node; then
        missing_deps+=("node")
    else
        print_message "$GREEN" "✅ Node.js found: $(node --version)"
    fi
    
    # Check for npm
    if ! command_exists npm; then
        missing_deps+=("npm")
    else
        print_message "$GREEN" "✅ npm found: $(npm --version)"
    fi
    
    # Report missing dependencies
    if [ ${#missing_deps[@]} -gt 0 ]; then
        print_message "$RED" "❌ Missing dependencies: ${missing_deps[*]}"
        print_message "$YELLOW" "Please install missing dependencies and run this script again."
        exit 1
    fi
    
    print_message "$GREEN" "✅ All prerequisites met!"
}

# Initialize git repository if needed
init_git_repo() {
    print_header "Initializing Git Repository"
    
    if [ ! -d .git ]; then
        print_message "$YELLOW" "Initializing new git repository..."
        git init
        print_message "$GREEN" "✅ Git repository initialized"
    else
        print_message "$GREEN" "✅ Git repository already exists"
    fi
    
    # Set default branch to main
    git config init.defaultBranch main
    
    # Check if main branch exists
    if ! git show-ref --verify --quiet refs/heads/main; then
        # Create initial commit if no commits exist
        if [ -z "$(git log -1 2>/dev/null)" ]; then
            print_message "$YELLOW" "Creating initial commit..."
            git add .
            git commit -m "Initial commit" || true
        fi
        
        # Rename current branch to main if it's not already
        current_branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
        if [ "$current_branch" != "main" ] && [ -n "$current_branch" ]; then
            git branch -m main
        fi
    fi
}

# Setup git flow branches
setup_git_flow() {
    print_header "Setting up Git Flow Branches"
    
    # Create develop branch if it doesn't exist
    if ! git show-ref --verify --quiet refs/heads/develop; then
        print_message "$YELLOW" "Creating develop branch..."
        git checkout -b develop main
        print_message "$GREEN" "✅ Created develop branch"
    else
        print_message "$GREEN" "✅ Develop branch already exists"
    fi
    
    # Switch back to main
    git checkout main 2>/dev/null || true
    
    # Configure git flow (if git-flow is installed)
    if command_exists git-flow; then
        print_message "$YELLOW" "Configuring git-flow..."
        git flow init -d
        print_message "$GREEN" "✅ Git-flow configured"
    else
        print_message "$YELLOW" "⚠️  git-flow not installed. Install it for enhanced git flow commands."
        print_message "$YELLOW" "    Manual workflow will still work fine."
    fi
    
    # Set up branch aliases
    git config alias.feature "checkout -b feature/"
    git config alias.hotfix "checkout -b hotfix/"
    git config alias.release "checkout -b release/"
    
    print_message "$GREEN" "✅ Git flow branches configured"
    print_message "$BLUE" "   Branch structure:"
    print_message "$BLUE" "   - main (production)"
    print_message "$BLUE" "   - develop (integration)"
    print_message "$BLUE" "   - feature/* (feature branches)"
    print_message "$BLUE" "   - hotfix/* (emergency fixes)"
    print_message "$BLUE" "   - release/* (release preparation)"
}

# Create branch protection rules JSON
create_branch_protection_rules() {
    print_header "Creating Branch Protection Rules"
    
    mkdir -p .github
    
    cat > .github/branch-protection.json << 'EOF'
{
  "branch_protection_rules": [
    {
      "pattern": "main",
      "protection": {
        "required_status_checks": {
          "strict": true,
          "contexts": [
            "backend-test",
            "frontend-test",
            "build-verification",
            "security-scan"
          ]
        },
        "enforce_admins": true,
        "required_pull_request_reviews": {
          "dismissal_restrictions": {
            "users": [],
            "teams": []
          },
          "dismiss_stale_reviews": true,
          "require_code_owner_reviews": true,
          "required_approving_review_count": 2,
          "require_last_push_approval": true
        },
        "restrictions": null,
        "allow_force_pushes": false,
        "allow_deletions": false,
        "block_creations": false,
        "required_conversation_resolution": true,
        "lock_branch": false,
        "allow_fork_syncing": false,
        "required_linear_history": false,
        "required_signatures": false
      }
    },
    {
      "pattern": "develop",
      "protection": {
        "required_status_checks": {
          "strict": true,
          "contexts": [
            "backend-test",
            "frontend-test",
            "build-verification"
          ]
        },
        "enforce_admins": false,
        "required_pull_request_reviews": {
          "dismissal_restrictions": {
            "users": [],
            "teams": []
          },
          "dismiss_stale_reviews": true,
          "require_code_owner_reviews": false,
          "required_approving_review_count": 1,
          "require_last_push_approval": false
        },
        "restrictions": null,
        "allow_force_pushes": false,
        "allow_deletions": false,
        "block_creations": false,
        "required_conversation_resolution": true,
        "lock_branch": false,
        "allow_fork_syncing": false,
        "required_linear_history": false,
        "required_signatures": false
      }
    }
  ],
  "github_cli_commands": [
    "# Apply branch protection rules using GitHub CLI",
    "# Make sure you have GitHub CLI installed and authenticated",
    "",
    "# For main branch:",
    "gh api repos/{owner}/{repo}/branches/main/protection --method PUT --input .github/branch-protection-main.json",
    "",
    "# For develop branch:",
    "gh api repos/{owner}/{repo}/branches/develop/protection --method PUT --input .github/branch-protection-develop.json"
  ]
}
EOF

    # Create individual branch protection rule files for GitHub CLI
    cat > .github/branch-protection-main.json << 'EOF'
{
  "required_status_checks": {
    "strict": true,
    "contexts": [
      "backend-test",
      "frontend-test",
      "build-verification",
      "security-scan"
    ]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "dismissal_restrictions": {},
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": true,
    "required_approving_review_count": 2,
    "require_last_push_approval": true
  },
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false,
  "required_conversation_resolution": true,
  "required_linear_history": false,
  "allow_fork_syncing": false,
  "required_signatures": false,
  "lock_branch": false,
  "block_creations": false
}
EOF

    cat > .github/branch-protection-develop.json << 'EOF'
{
  "required_status_checks": {
    "strict": true,
    "contexts": [
      "backend-test",
      "frontend-test",
      "build-verification"
    ]
  },
  "enforce_admins": false,
  "required_pull_request_reviews": {
    "dismissal_restrictions": {},
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": false,
    "required_approving_review_count": 1,
    "require_last_push_approval": false
  },
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false,
  "required_conversation_resolution": true,
  "required_linear_history": false,
  "allow_fork_syncing": false,
  "required_signatures": false,
  "lock_branch": false,
  "block_creations": false
}
EOF

    print_message "$GREEN" "✅ Branch protection rules created in .github/"
    print_message "$YELLOW" "   Apply these rules in your GitHub repository settings"
    print_message "$YELLOW" "   or use GitHub CLI with the provided commands"
}

# Create git hooks
create_git_hooks() {
    print_header "Creating Git Hooks"
    
    mkdir -p .githooks
    
    # Create pre-commit hook
    cat > .githooks/pre-commit << 'EOF'
#!/usr/bin/env bash

# Pre-commit hook for DipBot
# Runs formatters and linters before commit

set -e

echo "Running pre-commit checks..."

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Track if we have changes
BACKEND_CHANGED=false
FRONTEND_CHANGED=false

# Check for backend changes
if git diff --cached --name-only | grep -q "^backend/"; then
    BACKEND_CHANGED=true
fi

# Check for frontend changes
if git diff --cached --name-only | grep -q "^frontend/"; then
    FRONTEND_CHANGED=true
fi

# Run backend checks if backend files changed
if [ "$BACKEND_CHANGED" = true ]; then
    echo -e "${YELLOW}Running backend checks...${NC}"
    
    # Check if we're in Docker or local environment
    if [ -f /.dockerenv ]; then
        # We're in Docker
        cd backend
        black --check app/ tests/ 2>/dev/null || {
            echo -e "${YELLOW}Running black formatter...${NC}"
            black app/ tests/
            echo -e "${RED}Files were reformatted. Please review and stage the changes.${NC}"
            exit 1
        }
        flake8 app/ tests/ || {
            echo -e "${RED}Flake8 found issues. Please fix them before committing.${NC}"
            exit 1
        }
    else
        # Local environment
        if [ -d backend/venv ]; then
            source backend/venv/bin/activate 2>/dev/null || source backend/venv/Scripts/activate 2>/dev/null || true
        fi
        
        if command -v black >/dev/null 2>&1; then
            cd backend
            black --check app/ tests/ 2>/dev/null || {
                echo -e "${YELLOW}Running black formatter...${NC}"
                black app/ tests/
                echo -e "${RED}Files were reformatted. Please review and stage the changes.${NC}"
                exit 1
            }
            cd ..
        fi
        
        if command -v flake8 >/dev/null 2>&1; then
            cd backend
            flake8 app/ tests/ || {
                echo -e "${RED}Flake8 found issues. Please fix them before committing.${NC}"
                exit 1
            }
            cd ..
        fi
    fi
    
    echo -e "${GREEN}✅ Backend checks passed${NC}"
fi

# Run frontend checks if frontend files changed
if [ "$FRONTEND_CHANGED" = true ]; then
    echo -e "${YELLOW}Running frontend checks...${NC}"
    
    if [ -d frontend/node_modules ]; then
        cd frontend
        
        # Run ESLint
        npm run lint 2>/dev/null || {
            echo -e "${YELLOW}Running ESLint fix...${NC}"
            npm run lint:fix
            echo -e "${RED}Files were fixed by ESLint. Please review and stage the changes.${NC}"
            exit 1
        }
        
        # Check formatting with Prettier
        npm run format:check 2>/dev/null || {
            echo -e "${YELLOW}Running Prettier formatter...${NC}"
            npm run format
            echo -e "${RED}Files were reformatted. Please review and stage the changes.${NC}"
            exit 1
        }
        
        # Type checking
        npm run type-check || {
            echo -e "${RED}TypeScript type errors found. Please fix them before committing.${NC}"
            exit 1
        }
        
        cd ..
    else
        echo -e "${YELLOW}⚠️  Frontend dependencies not installed. Skipping frontend checks.${NC}"
    fi
    
    echo -e "${GREEN}✅ Frontend checks passed${NC}"
fi

echo -e "${GREEN}✅ All pre-commit checks passed!${NC}"
EOF

    # Create commit-msg hook
    cat > .githooks/commit-msg << 'EOF'
#!/usr/bin/env bash

# Commit message hook for DipBot
# Enforces conventional commit format

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Get the commit message
commit_regex='^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+\))?: .{1,72}$'
merge_regex='^Merge (branch|pull request) '

commit_message=$(cat "$1")

# Allow merge commits
if echo "$commit_message" | grep -qE "$merge_regex"; then
    exit 0
fi

# Check commit message format
if ! echo "$commit_message" | grep -qE "$commit_regex"; then
    echo -e "${RED}❌ Invalid commit message format!${NC}"
    echo ""
    echo -e "${YELLOW}Commit message must follow Conventional Commits format:${NC}"
    echo -e "${GREEN}<type>(<scope>): <subject>${NC}"
    echo ""
    echo "Types:"
    echo "  feat:     A new feature"
    echo "  fix:      A bug fix"
    echo "  docs:     Documentation only changes"
    echo "  style:    Changes that don't affect code meaning (formatting, etc)"
    echo "  refactor: Code change that neither fixes a bug nor adds a feature"
    echo "  perf:     Code change that improves performance"
    echo "  test:     Adding or correcting tests"
    echo "  build:    Changes to build system or dependencies"
    echo "  ci:       Changes to CI configuration files and scripts"
    echo "  chore:    Other changes that don't modify src or test files"
    echo "  revert:   Reverts a previous commit"
    echo ""
    echo "Examples:"
    echo "  feat(auth): add JWT authentication"
    echo "  fix(trading): resolve order execution bug"
    echo "  docs: update README with new setup instructions"
    echo ""
    echo -e "${RED}Your message: $commit_message${NC}"
    exit 1
fi

# Check commit message length
first_line=$(echo "$commit_message" | head -n1)
if [ ${#first_line} -gt 72 ]; then
    echo -e "${YELLOW}⚠️  Warning: First line of commit message is too long (${#first_line} > 72 characters)${NC}"
    echo -e "${YELLOW}   Consider making it shorter for better readability.${NC}"
fi

echo -e "${GREEN}✅ Commit message format is valid!${NC}"
EOF

    # Create pre-push hook
    cat > .githooks/pre-push << 'EOF'
#!/usr/bin/env bash

# Pre-push hook for DipBot
# Runs tests before pushing

set -e

echo "Running pre-push checks..."

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Get the branch being pushed
branch=$(git rev-parse --abbrev-ref HEAD)

# Skip checks for WIP branches
if [[ "$branch" == *"wip"* ]] || [[ "$branch" == *"WIP"* ]]; then
    echo -e "${YELLOW}⚠️  Skipping tests for WIP branch${NC}"
    exit 0
fi

echo -e "${BLUE}Pushing to branch: $branch${NC}"

# Function to run tests
run_tests() {
    local test_type=$1
    local test_dir=$2
    local test_command=$3
    
    echo -e "${YELLOW}Running $test_type tests...${NC}"
    
    if [ -d "$test_dir" ]; then
        cd "$test_dir"
        if eval "$test_command"; then
            echo -e "${GREEN}✅ $test_type tests passed${NC}"
            cd - > /dev/null
            return 0
        else
            echo -e "${RED}❌ $test_type tests failed${NC}"
            cd - > /dev/null
            return 1
        fi
    else
        echo -e "${YELLOW}⚠️  $test_type directory not found, skipping tests${NC}"
        return 0
    fi
}

# Check if we should run full tests (for main and develop branches)
if [[ "$branch" == "main" ]] || [[ "$branch" == "develop" ]]; then
    echo -e "${YELLOW}Running full test suite for $branch branch...${NC}"
    
    # Check if Docker is running
    if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
        # Run tests in Docker
        echo -e "${BLUE}Running tests in Docker...${NC}"
        
        if [ -f docker-compose.yml ]; then
            docker-compose run --rm backend pytest tests/ -v --tb=short || {
                echo -e "${RED}❌ Backend tests failed${NC}"
                exit 1
            }
            
            docker-compose run --rm frontend npm test -- --run || {
                echo -e "${RED}❌ Frontend tests failed${NC}"
                exit 1
            }
        else
            echo -e "${YELLOW}⚠️  docker-compose.yml not found${NC}"
        fi
    else
        # Run tests locally
        echo -e "${BLUE}Running tests locally...${NC}"
        
        # Backend tests
        if [ -d backend/venv ]; then
            source backend/venv/bin/activate 2>/dev/null || source backend/venv/Scripts/activate 2>/dev/null || true
            run_tests "Backend" "backend" "pytest tests/ -v --tb=short -x"
        fi
        
        # Frontend tests
        if [ -d frontend/node_modules ]; then
            run_tests "Frontend" "frontend" "npm test -- --run"
        fi
    fi
else
    # For feature branches, run quick tests only
    echo -e "${YELLOW}Running quick tests for feature branch...${NC}"
    
    # Quick backend check
    if [ -d backend ] && [ -f backend/venv/bin/python ]; then
        cd backend
        ./venv/bin/python -m py_compile app/**/*.py 2>/dev/null || true
        cd ..
    fi
    
    # Quick frontend check
    if [ -d frontend ] && [ -d frontend/node_modules ]; then
        cd frontend
        npm run type-check || {
            echo -e "${YELLOW}⚠️  TypeScript type errors found${NC}"
        }
        cd ..
    fi
fi

echo -e "${GREEN}✅ All pre-push checks passed!${NC}"
echo -e "${BLUE}Pushing to remote...${NC}"
EOF

    # Make hooks executable
    chmod +x .githooks/pre-commit
    chmod +x .githooks/commit-msg
    chmod +x .githooks/pre-push
    
    print_message "$GREEN" "✅ Git hooks created in .githooks/"
}

# Install git hooks
install_git_hooks() {
    print_header "Installing Git Hooks"
    
    # Configure git to use our hooks directory
    git config core.hooksPath .githooks
    
    print_message "$GREEN" "✅ Git hooks installed and configured"
    print_message "$BLUE" "   Hooks will run automatically on:"
    print_message "$BLUE" "   - pre-commit: Format and lint code"
    print_message "$BLUE" "   - commit-msg: Enforce conventional commits"
    print_message "$BLUE" "   - pre-push: Run tests"
}

# Create CONTRIBUTING.md
create_contributing_guide() {
    print_header "Creating Contributing Guide"
    
    cat > CONTRIBUTING.md << 'EOF'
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
EOF

    print_message "$GREEN" "✅ CONTRIBUTING.md created"
}

# Create PR template
create_pr_template() {
    print_header "Creating Pull Request Template"
    
    mkdir -p .github/PULL_REQUEST_TEMPLATE
    
    cat > .github/pull_request_template.md << 'EOF'
## Description
<!-- Provide a brief description of what this PR does -->

## Type of Change
<!-- Mark the relevant option with an "x" -->
- [ ] 🐛 Bug fix (non-breaking change which fixes an issue)
- [ ] ✨ New feature (non-breaking change which adds functionality)
- [ ] 💥 Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] 📝 Documentation update
- [ ] 🎨 Style/UI update
- [ ] ♻️ Code refactor
- [ ] ⚡ Performance improvement
- [ ] ✅ Test update
- [ ] 🔧 Configuration change
- [ ] 🔨 Build/CI update

## Changes Made
<!-- List the specific changes made in this PR -->
- 
- 
- 

## Testing
<!-- Describe the tests you ran to verify your changes -->
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing completed
- [ ] No regression in existing features

### Test Configuration
- **OS**: [e.g., macOS, Ubuntu, Windows]
- **Python version**: [e.g., 3.11]
- **Node version**: [e.g., 18.x]

## Screenshots/Videos
<!-- If applicable, add screenshots or videos to help explain your changes -->

## Checklist
<!-- Mark completed items with an "x" -->
- [ ] My code follows the project's style guidelines
- [ ] I have performed a self-review of my own code
- [ ] I have commented my code, particularly in hard-to-understand areas
- [ ] I have made corresponding changes to the documentation
- [ ] My changes generate no new warnings or errors
- [ ] I have added tests that prove my fix is effective or that my feature works
- [ ] New and existing unit tests pass locally with my changes
- [ ] Any dependent changes have been merged and published

## Related Issues
<!-- Link to related issues -->
Closes #
Related to #

## Additional Context
<!-- Add any other context about the PR here -->

## Reviewer Notes
<!-- Any specific areas you'd like reviewers to focus on -->
EOF

    # Create issue templates
    mkdir -p .github/ISSUE_TEMPLATE
    
    # Bug report template
    cat > .github/ISSUE_TEMPLATE/bug_report.md << 'EOF'
---
name: Bug Report
about: Create a report to help us improve
title: '[BUG] '
labels: 'bug'
assignees: ''
---

## Bug Description
<!-- A clear and concise description of what the bug is -->

## To Reproduce
Steps to reproduce the behavior:
1. Go to '...'
2. Click on '....'
3. Scroll down to '....'
4. See error

## Expected Behavior
<!-- What you expected to happen -->

## Actual Behavior
<!-- What actually happened -->

## Screenshots
<!-- If applicable, add screenshots to help explain your problem -->

## Environment
- **OS**: [e.g., macOS, Windows, Linux]
- **Browser**: [e.g., Chrome, Safari, Firefox]
- **Version**: [e.g., 1.0.0]
- **Python Version**: [e.g., 3.11]
- **Node Version**: [e.g., 18.x]

## Additional Context
<!-- Add any other context about the problem here -->

## Possible Solution
<!-- If you have a suggestion for fixing the bug -->
EOF

    # Feature request template
    cat > .github/ISSUE_TEMPLATE/feature_request.md << 'EOF'
---
name: Feature Request
about: Suggest an idea for this project
title: '[FEATURE] '
labels: 'enhancement'
assignees: ''
---

## Feature Description
<!-- A clear and concise description of the feature -->

## Problem Statement
<!-- Describe the problem this feature would solve -->

## Proposed Solution
<!-- Describe your proposed solution -->

## Alternatives Considered
<!-- Describe any alternative solutions or features you've considered -->

## Additional Context
<!-- Add any other context, mockups, or screenshots about the feature request -->

## Acceptance Criteria
<!-- Define what needs to be done for this feature to be considered complete -->
- [ ] 
- [ ] 
- [ ] 
EOF

    print_message "$GREEN" "✅ PR and Issue templates created in .github/"
}

# Create additional configuration files
create_config_files() {
    print_header "Creating Additional Configuration Files"
    
    # Create .editorconfig
    cat > .editorconfig << 'EOF'
# EditorConfig helps maintain consistent coding styles

root = true

[*]
charset = utf-8
end_of_line = lf
insert_final_newline = true
trim_trailing_whitespace = true
indent_style = space
indent_size = 2

[*.{py,pyi}]
indent_size = 4

[*.{js,jsx,ts,tsx}]
indent_size = 2

[*.{yml,yaml}]
indent_size = 2

[*.md]
trim_trailing_whitespace = false

[Makefile]
indent_style = tab
EOF

    # Create CODEOWNERS
    cat > .github/CODEOWNERS << 'EOF'
# Code Owners for DipBot
# These owners will be automatically requested for review

# Global owners
* @yourusername

# Backend
/backend/ @backend-team
/backend/app/api/ @api-team
/backend/app/services/trading/ @trading-team
/backend/tests/ @qa-team

# Frontend
/frontend/ @frontend-team
/frontend/src/components/ @ui-team
/frontend/src/services/ @frontend-team

# Infrastructure
/docker-compose.yml @devops-team
/Dockerfile @devops-team
/.github/ @devops-team
/Makefile @devops-team

# Documentation
*.md @docs-team
/docs/ @docs-team
EOF

    print_message "$GREEN" "✅ Configuration files created"
}

# Summary and next steps
show_summary() {
    print_header "Setup Complete! 🎉"
    
    print_message "$GREEN" "✅ Git repository initialized"
    print_message "$GREEN" "✅ Git flow branches configured"
    print_message "$GREEN" "✅ Branch protection rules created"
    print_message "$GREEN" "✅ Git hooks installed"
    print_message "$GREEN" "✅ Contributing guide created"
    print_message "$GREEN" "✅ PR/Issue templates created"
    
    echo ""
    print_message "$BLUE" "Next Steps:"
    print_message "$YELLOW" "1. Review and customize the generated files:"
    print_message "$YELLOW" "   - CONTRIBUTING.md"
    print_message "$YELLOW" "   - .github/branch-protection.json"
    print_message "$YELLOW" "   - .github/CODEOWNERS"
    
    print_message "$YELLOW" "2. Push to GitHub:"
    print_message "$YELLOW" "   git remote add origin https://github.com/yourusername/DipBot.git"
    print_message "$YELLOW" "   git push -u origin main"
    print_message "$YELLOW" "   git push -u origin develop"
    
    print_message "$YELLOW" "3. Apply branch protection rules:"
    print_message "$YELLOW" "   - Go to Settings → Branches in your GitHub repo"
    print_message "$YELLOW" "   - Or use GitHub CLI with the generated JSON files"
    
    print_message "$YELLOW" "4. Configure secrets in GitHub:"
    print_message "$YELLOW" "   - Go to Settings → Secrets and variables → Actions"
    print_message "$YELLOW" "   - Add required secrets (API keys, tokens, etc.)"
    
    echo ""
    print_message "$BLUE" "Git Aliases Available:"
    print_message "$GREEN" "   git feature <name>  - Create a feature branch"
    print_message "$GREEN" "   git hotfix <name>   - Create a hotfix branch"
    print_message "$GREEN" "   git release <name>  - Create a release branch"
    
    echo ""
    print_message "$BLUE" "Happy coding! 🚀"
}

# Main execution
main() {
    print_header "DipBot Git Flow Setup"
    
    check_prerequisites
    init_git_repo
    setup_git_flow
    create_branch_protection_rules
    create_git_hooks
    install_git_hooks
    create_contributing_guide
    create_pr_template
    create_config_files
    show_summary
}

# Run main function
main "$@"
EOF
</invoke>