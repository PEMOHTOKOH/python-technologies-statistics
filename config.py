"""Project configuration shared by the scraping and analysis parts."""

from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"  # vacancies_YYYY-MM-DD.csv snapshots
CACHE_DIR = DATA_DIR / "cache"  # cached vacancy descriptions
DESCRIPTIONS_CACHE_FILE = CACHE_DIR / "descriptions.json"
RESULTS_DIR = BASE_DIR / "results"  # results/YYYY-MM-DD/*.png|csv
HISTORY_DIR = RESULTS_DIR / "history"
LATEST_RESULTS_DIR = RESULTS_DIR / "latest"

VACANCIES_FILE_PREFIX = "vacancies_"
DATE_FORMAT = "%Y-%m-%d"

# --------------------------------------------------------------------------- #
# Scraping (jobs.dou.ua, public pages only, no authorization)
# --------------------------------------------------------------------------- #
BASE_URL = "https://jobs.dou.ua"
VACANCIES_PATH = "/vacancies/"
XHR_LOAD_PATH = "/vacancies/xhr-load/"
CATEGORY = "Python"

# DOU `exp` query parameter -> human readable level.
EXPERIENCE_LEVELS = {
    "0-1": "junior (0-1 y)",
    "1-3": "middle (1-3 y)",
    "3-5": "senior (3-5 y)",
    "5plus": "senior+ (5+ y)",
}
# Vacancies present in the category but without any experience filter.
UNSPECIFIED_LEVEL = "unspecified"

MAX_CONCURRENT_REQUESTS = 5
REQUEST_DELAY_SECONDS = 0.3  # polite pause before every request
REQUEST_TIMEOUT_SECONDS = 30
REQUEST_RETRIES = 3
USE_DESCRIPTIONS_CACHE = True  # do not re-download descriptions we already have

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept-Language": "uk,en;q=0.9",
}

# --------------------------------------------------------------------------- #
# Analysis
# --------------------------------------------------------------------------- #
TOP_TECHNOLOGIES = 30  # bars on the main chart
TOP_KEYWORDS = 40  # config-free keyword chart
HISTORY_TOP_TECHNOLOGIES = 12  # lines on the history chart
MIN_VACANCIES_FOR_SALARY = 3  # min vacancies with salary to show a technology

# Technology name -> regex patterns searched in "title + description".
# Matching is case-insensitive; wrap a pattern in (?-i:...) to make it case-sensitive
# (useful for short/ambiguous words: "REST" vs "the rest", "SOLID" vs "solid").
# Patterns are wrapped with "word" boundaries that also respect symbols like + # .
TECHNOLOGIES: dict[str, list[str]] = {
    # Core / languages
    "Python": [r"python"],
    "JavaScript": [r"javascript", r"js"],
    "TypeScript": [r"typescript", r"(?-i:TS)"],
    "Go": [r"golang"],
    "Java": [r"java"],
    "C++": [r"c\+\+"],
    "Rust": [r"rust"],
    "Bash": [r"bash", r"shell scripting"],
    # Web frameworks
    "Django": [r"django"],
    "DRF": [r"drf", r"django rest framework", r"django-rest-framework"],
    "Flask": [r"flask"],
    "FastAPI": [r"fastapi", r"fast api"],
    "aiohttp": [r"aiohttp"],
    "Pydantic": [r"pydantic"],
    "SQLAlchemy": [r"sqlalchemy"],
    "Alembic": [r"alembic"],
    "Celery": [r"celery"],
    "asyncio": [r"asyncio", r"async/await", r"async"],
    # API & architecture
    "REST": [r"(?-i:REST)", r"restful", r"rest api", r"rest-api"],
    "GraphQL": [r"graphql"],
    "gRPC": [r"grpc"],
    "WebSockets": [r"websockets?"],
    "Microservices": [r"microservices?", r"мікросервіс\w*", r"микросервис\w*"],
    "OOP": [r"oop", r"ооп", r"object-oriented"],
    "SOLID": [r"(?-i:SOLID)"],
    "Design patterns": [r"design patterns?", r"патерн\w*", r"паттерн\w*"],
    "Algorithms": [r"algorithms?", r"data structures", r"алгоритм\w*"],
    # Databases
    "SQL": [r"sql"],
    "PostgreSQL": [r"postgres", r"postgresql", r"postgre"],
    "MySQL": [r"mysql"],
    "NoSQL": [r"nosql"],
    "MongoDB": [r"mongo", r"mongodb"],
    "Redis": [r"redis"],
    "Elasticsearch": [r"elasticsearch", r"elastic search", r"opensearch"],
    "ClickHouse": [r"clickhouse"],
    "Snowflake": [r"snowflake"],
    # Queues / streaming
    "RabbitMQ": [r"rabbitmq", r"rabbit mq"],
    "Kafka": [r"kafka"],
    # DevOps / Cloud
    "Docker": [r"docker", r"docker-compose"],
    "Kubernetes": [r"kubernetes", r"k8s"],
    "AWS": [r"aws", r"amazon web services"],
    "GCP": [r"gcp", r"google cloud"],
    "Azure": [r"azure"],
    "Terraform": [r"terraform"],
    "CI/CD": [r"ci/cd", r"ci / cd", r"cicd", r"continuous integration"],
    "GitHub Actions": [r"github actions"],
    "GitLab CI": [r"gitlab ci", r"gitlab-ci"],
    "Linux": [r"linux", r"unix", r"ubuntu", r"debian"],
    "Nginx": [r"nginx"],
    "Git": [r"git", r"github", r"gitlab", r"bitbucket"],
    # Testing
    "Pytest": [r"pytest"],
    "Unit testing": [r"unit tests?", r"unittest", r"unit-tests?", r"tdd"],
    # Frontend
    "React": [r"react", r"react\.js", r"reactjs"],
    "Vue": [r"vue", r"vue\.js", r"vuejs"],
    "Angular": [r"angular"],
    "HTML": [r"html", r"html5"],
    "CSS": [r"css", r"css3"],
    # Data / ML / AI
    "Pandas": [r"pandas"],
    "NumPy": [r"numpy"],
    "Spark": [r"spark", r"pyspark"],
    "Airflow": [r"airflow"],
    "Machine Learning": [r"machine learning", r"(?-i:ML)", r"машинн\w* навчанн\w*"],
    "Deep Learning": [r"deep learning"],
    "PyTorch": [r"pytorch", r"torch"],
    "TensorFlow": [r"tensorflow"],
    "scikit-learn": [r"scikit-learn", r"sklearn"],
    "LLM": [r"llms?", r"large language models?"],
    "OpenAI": [r"openai", r"chatgpt", r"gpt-\d\w*"],
    "LangChain": [r"langchain"],
    "LangGraph": [r"langgraph"],
    "RAG": [r"rag"],
    "AI agents": [r"ai agents?", r"agentic", r"ai-агент\w*"],
    "AI coding assistants": [r"claude", r"copilot", r"(?-i:Cursor)", r"codex", r"windsurf"],
    "NLP": [r"nlp"],
    "Computer Vision": [r"computer vision", r"opencv"],
    "Artificial Intelligence": [r"(?-i:AI)", r"artificial intelligence", r"штучн\w* інтелект\w*"],
    # Scraping
    "Scrapy": [r"scrapy"],
    "Selenium": [r"selenium"],
    "Playwright": [r"playwright"],
    "BeautifulSoup": [r"beautifulsoup", r"beautiful soup", r"bs4"],
    # Process
    "Agile/Scrum": [r"agile", r"scrum", r"kanban"],
    "Jira": [r"jira"],
}

# Words ignored by the config-free keyword analysis (on top of English stop-words).
KEYWORD_EXTRA_STOPWORDS = {
    "experience", "years", "year", "work", "working", "team", "teams", "developer",
    "developers", "development", "engineer", "engineers", "engineering", "senior",
    "middle", "junior", "lead", "strong", "good", "knowledge", "skills", "skill",
    "understanding", "ability", "requirements", "responsibilities", "will", "would",
    "company", "product", "products", "project", "projects", "client", "clients",
    "we", "you", "our", "your", "us", "new", "plus", "nice", "must", "including",
    "etc", "e.g", "i.e", "level", "english", "upper-intermediate", "intermediate",
    "communication", "offer", "benefits", "join", "looking", "help", "build",
    "building", "design", "solutions", "solution", "systems", "system", "based",
    "using", "use", "high", "quality", "best", "practices", "remote", "office",
    "time", "part", "full", "software", "technical", "technologies", "technology",
    "tools", "environment", "role", "position", "business", "service", "services",
    "support", "data", "code", "application", "applications", "platform", "across",
    "within", "highly", "hands-on", "end-to-end", "well", "make", "like", "also",
    "one", "two", "three", "per", "day", "days", "salary", "paid", "vacation",
    "opportunity", "opportunities", "growth", "learning", "global", "world",
    "customers", "customer", "users", "user", "real", "great", "strong", "deep",
    "solid", "excellent", "familiarity", "familiar", "proficiency", "proficient",
    "preferred", "required", "desirable", "bonus", "relevant", "similar", "related",
    "least", "process", "processes", "approach", "ensure", "maintain", "develop",
    "implement", "create", "manage", "provide", "improve", "write", "writing",
    "collaborate", "closely", "contribute", "participate", "drive", "own",
    "ownership", "independently", "fast", "modern", "scalable", "reliable",
    "production", "complex", "key", "main", "core", "first", "first-class", "u",
    "a1", "a2", "b1", "b2", "c1", "c2",  # English levels
    "professional", "management", "review", "reviews", "performance", "decisions",
    "decision", "tech", "insurance", "features", "feature", "take", "tasks", "task",
    "workflows", "workflow", "coding", "health", "impact", "collaboration", "stack",
    "requirement", "practical", "practice", "environments", "maintainable", "clean",
    "ideally", "industry", "fintech", "startup", "europe", "ukraine", "cet",
    "benefit", "medical", "insurance", "flexible", "schedule", "hours", "interview",
    "stage", "stages", "screening", "call", "final", "cv", "apply", "send", "hr",
    "expertise", "language", "languages", "competitive", "clear", "leave", "deliver",
    "access", "platforms", "culture", "focus", "sick", "countries", "standard",
    "standards", "personal", "compensation", "equipment", "budget", "friendly",
}
