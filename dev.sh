#!/bin/bash
# Start the Recipe Box development stack (postgres, api, ui).
#   ./dev.sh            start in the background
#   ./dev.sh --verbose  start and follow logs (Ctrl+C stops everything)
#   ./dev.sh --reset    wipe the database volume first

GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

VERBOSE=false
RESET=false
for arg in "$@"; do
    case $arg in
        --verbose|-v) VERBOSE=true ;;
        --reset|-r) RESET=true ;;
    esac
done

echo -e "${BLUE}Starting Recipe Box...${NC}"

if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}Docker is not running. Start Docker Desktop and try again.${NC}"
    exit 1
fi

if [ "$RESET" = true ]; then
    echo -e "${YELLOW}Resetting database and volumes (clears all data)...${NC}"
    docker compose down -v > /dev/null 2>&1 || true
else
    docker compose down > /dev/null 2>&1 || true
fi

cleanup() {
    echo -e "\n${YELLOW}Stopping services...${NC}"
    docker compose down > /dev/null 2>&1 || true
    exit 0
}
trap cleanup INT TERM

if ! docker compose up -d --build; then
    echo -e "${RED}Docker Compose failed to start.${NC}"
    exit 1
fi

echo -e "${GREEN}Services started.${NC}"
echo -e "${YELLOW}   UI:          http://localhost:3100${NC}"
echo -e "${YELLOW}   API:         http://localhost:8100  (docs at /docs, health at /health)${NC}"
echo -e "${YELLOW}   Sample site: http://localhost:8100/sample-site/${NC}"
echo -e "${YELLOW}   Postgres:    localhost:5433  (postgres / postgres / recipebox)${NC}"

if [ "$VERBOSE" = true ]; then
    echo -e "${YELLOW}   Press Ctrl+C to stop all services${NC}\n"
    docker compose logs -f
fi
