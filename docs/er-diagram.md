# ER-диаграмма

```mermaid
erDiagram
    USER ||--o| MENTOR_PROFILE : has
    USER ||--o{ ENROLLMENT : makes
    USER ||--o{ REVIEW : writes
    MENTOR_PROFILE ||--o{ WORKSHOP : conducts
    WORKSHOP ||--o{ ENROLLMENT : receives
    WORKSHOP ||--o{ REVIEW : gets
    SKILL }o--o{ WORKSHOP : tags
    SKILL }o--o{ MENTOR_PROFILE : known_by

    USER {
        int id PK
        string name
        string email UK
        string password_hash
    }
    MENTOR_PROFILE {
        int user_id PK
        text experience
        string format "online/offline/both"
        int price "0 = free"
    }
    SKILL {
        int id PK
        string name UK
    }
    WORKSHOP {
        int id PK
        int mentor_id FK
        string title
        text description
        text program
        text requirements
        datetime starts_at
        int duration_min
        int max_participants
        string format
        int price
    }
    ENROLLMENT {
        int id PK
        int workshop_id FK
        int user_id FK
        string status
        datetime created_at
    }
    REVIEW {
        int id PK
        int workshop_id FK
        int user_id FK
        int rating "1-5"
        text text
        datetime created_at
    }
```