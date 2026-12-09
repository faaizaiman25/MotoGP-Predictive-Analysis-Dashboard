# MotoGP Predictive Analysis Dashboard – Data Dictionary

## 1. COUNTRY

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| country_id | BIGINT | PK | Unique country identifier |
| country_name | VARCHAR(100) | UNIQUE, NOT NULL | Country name |

## 2. RIDER

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| rider_id | BIGINT | PK | Unique rider identifier |
| rider_name | VARCHAR(100) | UNIQUE, NOT NULL | Rider name |
| country_id | BIGINT | FK | References COUNTRY |

## 3. CONSTRUCTOR

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| constructor_id | BIGINT | PK | Unique constructor identifier |
| constructor_name | VARCHAR(100) | UNIQUE, NOT NULL | Constructor name |

## 4. TEAM

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| team_id | BIGINT | PK | Unique team identifier |
| team_name | VARCHAR(150) | UNIQUE, NOT NULL | Team name |
| constructor_id | BIGINT | FK | References CONSTRUCTOR |

## 5. SEASON

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| season_id | BIGINT | PK | Unique season identifier |
| season_year | SMALLINT | UNIQUE, NOT NULL | MotoGP season year |

## 6. RIDER_SEASON

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| rider_season_id | BIGINT | PK | Unique rider-season identifier |
| rider_id | BIGINT | FK | References RIDER |
| season_id | BIGINT | FK | References SEASON |
| rider_number | INTEGER | NOT NULL | Rider's racing number for that season |

**Unique constraint:** (rider_id, season_id)

## 7. CIRCUIT

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| circuit_id | BIGINT | PK | Unique circuit identifier |
| circuit_name | VARCHAR(150) | UNIQUE, NOT NULL | Circuit name |

## 8. EVENT

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| event_pk | BIGINT | PK | Internal event identifier |
| event_source_id | VARCHAR(100) | UNIQUE, NOT NULL | Original event ID from source |
| event_name | VARCHAR(150) | NOT NULL | Event name |
| season_id | BIGINT | FK | References SEASON |
| circuit_id | BIGINT | FK | References CIRCUIT |

## 9. SESSION

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| session_pk | BIGINT | PK | Internal session identifier |
| session_source_id | VARCHAR(100) | UNIQUE, NOT NULL | Original session ID from source |
| event_pk | BIGINT | FK | References EVENT |
| session_type | VARCHAR(20) | NOT NULL | Session type, e.g. RAC or SPR |
| session_date | DATE | NOT NULL | Session date |

## 10. RIDER_TEAM_ASSIGNMENT

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| assignment_id | BIGINT | PK | Unique rider-team assignment identifier |
| rider_season_id | BIGINT | FK | References RIDER_SEASON |
| team_id | BIGINT | FK | References TEAM |

**Unique constraint:** (rider_season_id, team_id)

## 11. RACE_RESULTS

| Field | Data Type | Constraint | Description |
|---|---|---|---|
| race_result_id | BIGINT | PK | Unique race result identifier |
| session_pk | BIGINT | FK | References SESSION |
| assignment_id | BIGINT | FK | References RIDER_TEAM_ASSIGNMENT |
| position | SMALLINT | NULL | Rider finishing position |
| points | NUMERIC(5,2) | NOT NULL | Points obtained |
| average_speed_kmh | NUMERIC(7,3) | NOT NULL | Average speed in km/h |
| total_laps | SMALLINT | NOT NULL | Total laps completed |
| race_time | VARCHAR(30) | NULL | Recorded race time |
| gap_to_winner | NUMERIC(10,3) | NULL | Time gap to race winner |
| gap_to_previous | NUMERIC(10,3) | NULL | Time gap to previous rider |
| status | VARCHAR(50) | NOT NULL | Rider race status |

**Unique constraint:** (session_pk, assignment_id)

---

## Relationship Summary

| Parent Entity | Child Entity | Cardinality |
|---|---|---|
| COUNTRY | RIDER | 1:M |
| CONSTRUCTOR | TEAM | 1:M |
| RIDER | RIDER_SEASON | 1:M |
| SEASON | RIDER_SEASON | 1:M |
| SEASON | EVENT | 1:M |
| CIRCUIT | EVENT | 1:M |
| EVENT | SESSION | 1:M |
| RIDER_SEASON | RIDER_TEAM_ASSIGNMENT | 1:M |
| TEAM | RIDER_TEAM_ASSIGNMENT | 1:M |
| SESSION | RACE_RESULTS | 1:M |
| RIDER_TEAM_ASSIGNMENT | RACE_RESULTS | 1:M |