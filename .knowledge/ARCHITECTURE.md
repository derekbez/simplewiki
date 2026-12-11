# 📐 Project Architecture: [Project Name]

## 🎯 Philosophy & Goals

This project is built on the principles of **Clean Code** and **Clean Architecture**. Our primary goals are to create a codebase that is:
1. **Robust and Testable:** Logic is separated from frameworks, making individual components easy to test without booting the entire application.
2. **Flexible and Extensible:** Future features or infrastructure changes (e.g., swapping a database) should require minimal changes to the core business logic.
3. **Maintainable:** The separation of concerns ensures that developers know exactly where to look when modifying a specific piece of functionality.

Since this is a personal, local project, we do not need to worry about complex authentication or permissioning, allowing us to focus purely on the core functional architecture.

## 🧱 Architectural Layout (The Layers)

We will structure the application into distinct layers, following the Onion/Hexagonal Architecture pattern. This dictates that the core business logic (the "Domain") should know nothing about how it's delivered (Flask) or stored (database).

The architecture consists of four main layers:

### 1. 🌐 Presentation Layer (The Edge/Flask)
*   **Responsibility:** This is the public interface of the application. It handles HTTP requests, validates input formats, and formats the response. It translates external requests into internal commands.
*   **Components:** Flask routes (`/api/v1/endpoint`), View functions, and request handling logic.
*   **Interaction:** It calls the Application Layer's services and never talks directly to the Domain or Infrastructure.
*   **Key Concept:** It is the "thin" layer—it should contain minimal logic, primarily delegating work.

### 2. ⚙️ Application Layer (The Orchestrator)
*   **Responsibility:** This layer coordinates the business tasks. It orchestrates the flow of data from the Presentation Layer down to the Domain, executes the core rules, and uses the Infrastructure layer to persist or retrieve data.
*   **Components:** Service classes (e.g., `WikiService`, `PostCreationService`).
*   **Interaction:** It receives requests from the Presentation Layer, uses the Domain rules, and relies on Repositories (part of Infrastructure) for data access.
*   **Key Concept:** It defines *what* happens, not *how* it happens.

### 3. 🧠 Domain Layer (The Core/Business Rules)
*   **Responsibility:** This is the heart of the application. It contains the pure, unchanging business logic (e.g., "A document must have a title," "A user can only edit their own content"). It is completely independent of Flask or the database.
*   **Components:** Entities (the core data objects, e.g., `WikiPage`), Value Objects, and Domain Services.
*   **Interaction:** It operates on the data structures provided by the Application Layer. It dictates the rules.
*   **Key Concept:** This layer is the most stable and the one we want to protect the most.

### 4. 💾 Infrastructure Layer (The Plumbing)
*   **Responsibility:** This layer handles external concerns—the details of *how* things are done. This includes database interactions, external API calls, logging, caching, and file system access.
*   **Components:** Repositories (Data Access Objects - DAOs), Database implementations (e.g., SQLAlchemy/SQLite wrappers), and external integration clients.
*   **Interaction:** The Application Layer talks to abstract interfaces (ports) defined in the Domain; the Infrastructure Layer implements those interfaces (adapters).
*   **Key Concept:** This layer contains the "messy" parts, but its implementation details are abstracted away from the core logic.

## 🗺️ Boundary Diagram Summary

| Layer | Role | Knows About | Depends On | Example Code |
| :--- | :--- | :--- | :--- | :--- |
| **Presentation** (Flask) | Handling HTTP requests. | Application Services. | Application Layer. | `routes.py` |
| **Application** (Services) | Orchestrating tasks. | Domain Entities & Repository Interfaces. | Domain & Infrastructure. | `services.py` |
| **Domain** (Entities) | Core business rules. | Nothing external (pure Python). | Self. | `models.py` |
| **Infrastructure** (Repositories) | Data storage and external details. | Domain Interfaces. | Domain Layer. | `database.py`, `repository.py` |

## ✨ How to Develop (The Workflow)

1.  **Define the Domain:** Start by defining your core Entities and the rules they must follow (`models.py`). Define abstract *interfaces* (Ports) for what data you need (e.g., `AbstractWikiPageRepository`).
2.  **Implement Infrastructure:** Write the concrete implementation of the data access (Adapter), usually in `repository.py`, that satisfies the Domain's interfaces.
3.  **Define the Application:** Write your service logic (`services.py`). This uses the domain entities and the repository interface.
4.  **Build the Presentation:** Finally, write the Flask routes (`routes.py`) that call your Application Services.

This layered approach ensures that if we decide to switch from SQLite to PostgreSQL, we only modify the **Infrastructure Layer** (the database implementation), and the **Domain** and **Application Layers** remain untouched.