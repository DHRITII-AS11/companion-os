"""Allowed module resources, specialist agents and source-aligned starter curriculum."""
RESOURCE_TYPES = {"workspace","task","course","lesson","learning_path","assessment","feed_item","challenge","project","content_draft","publishing_task","integration","financial_entry","opportunity","goal","habit","milestone","reminder","notification","skill","portfolio_item","daily_mission","review","companion_profile","avatar_asset","engineering_attempt","engineering_reward","engineering_achievement","academy_mission","academy_project","evidence_item","academy_team","career_profile","pattern_attempt","pattern_reward","agent_tool_execution","media_job","incident_session","knowledge_document","knowledge_quiz","skill_refresh","agent_plan","lesson_progress"}
AGENTS = {
 "research":{"name":"Research Agent","scope":"Research briefs and source checklists"},
 "tutor":{"name":"Academic Tutor","scope":"Concept explanations and lesson scaffolding"},
 "problem_solver":{"name":"Problem-Solving Agent","scope":"Practice plans and algorithm hints"},
 "engineer":{"name":"Engineering Agent","scope":"Implementation plans and review checklists"},
 "debugger":{"name":"Debugging Agent","scope":"Root-cause analysis and reproduction plans"},
 "creator":{"name":"Creator Agent","scope":"Platform-specific content drafts"},
 "career":{"name":"Career Agent","scope":"Internship and freelancing preparation"},
 "reviewer":{"name":"Quality Reviewer","scope":"Completeness and consistency review"},
}
STARTER_COURSES = [
 ("Computer & Developer Foundations",["How Computers Work","Developer Environment","Programming Foundations"]),
 ("Software Engineering & Web Development",["Web Foundations","Frontend Engineering","Backend Engineering","Production Engineering"]),
 ("Data Structures, Algorithms & Problem Solving",["Complexity Analysis","Core Data Structures","Searching and Sorting","Graphs and Dynamic Programming"]),
 ("Industrial Engineering & Startup Practices",["Issues and Acceptance Criteria","Sprint Planning and Estimation","Code Review and Pull Requests","CI/CD and Production Debugging"]),
 ("Internship, Freelancing & Career Readiness",["Resume Evidence","Technical Interviews","Client Discovery and Estimation","Communication and Leadership"]),
 ("AI & Machine Learning Engineering",["Python for Data and ML","Data Preparation and Feature Engineering","Supervised Learning and Model Evaluation","Unsupervised Learning and Representation","Model Serving and Monitoring","Applied ML Capstone"]),
 ("LLM, RAG & Generative AI Systems",["LLM and Tokenization Foundations","Embeddings and Vector Retrieval","Document Ingestion and Chunking","Grounded Generation and Evaluation","RAG Security and Reliability","Production Knowledge Assistant Capstone"]),
 ("AI Agent Engineering",["Agent Design and Tool Contracts","Permissions and Human Approval","Planning and Task Decomposition","Memory and State Management","Multi-Agent Orchestration and Reliability","Agent System Capstone"]),
 ("Cloud, DevOps & Site Reliability",["Linux and Networking Foundations","Containers and Docker","CI/CD and Release Engineering","Cloud Deployment and Infrastructure","Observability and Incident Response","Production Reliability Capstone"]),
 ("Cybersecurity Engineering",["Security Fundamentals and Threat Modeling","Identity, Authentication and Authorization","Web Application Security","Network and Cloud Security","Vulnerability Management and Secure SDLC","Incident Response and Security Capstone"]),
 ("Data Engineering & Analytics",["SQL and Relational Modeling","Data Ingestion and ETL Pipelines","Data Quality and Validation","Workflow Orchestration","Warehousing and Analytics","Reliable Data Platform Capstone"]),
]
STARTER_CHALLENGES = [
 ("Array frequency counter","Implement a frequency map and explain its complexity.","easy","dsa"),
 ("Binary search boundary","Find the first index whose value is at least a target.","medium","dsa"),
 ("Debug a null reference","Create a root-cause checklist for a null-reference API failure.","easy","debugging"),
 ("Design a task REST API","Specify routes, validation, persistence and error responses.","medium","backend"),
 ("Review a pull request","Review correctness, readability, tests and security.","medium","industry"),
]
DAILY_CATEGORIES = ["Computer & OS","Programming","DSA & Logic","Web Development","AI & Technology","Debugging","Developer Tools","Cybersecurity","UI/UX & Creativity","Content Creation","Career Development","Leadership"]
