# CSV Evidence Role Report

The CSV files are exports or derived audit views aligned with the reviewed analytical workbook.

| File | Evidentiary role | Classification | Release handling |
|---|---|---|---|
| participant_profiles_clean.csv | Supports sample composition and participant-level context using compact deidentified fields. | Core supporting | Review before public release |
| interview_index_clean.csv | Links stable participant IDs to transcript records, response counts, coding-unit counts, and validation status. | Administrative traceability | Review before public release |
| transcript_index.csv | Documents the transcript record available for each participant without inventing timestamps or session metadata. | Administrative traceability | Controlled |
| response_matrix_clean.csv | Provides the 166 processed participant-by-topic response records used for analysis. | Core evidence | Controlled until consent check |
| open_coding_appendix_clean.csv | Connects 461 retained meaning units to open codes, focused codes, categories, and framework phases. | Core evidence | Controlled until consent check |
| coding_validation_register.csv | Records final author and coding-team approval for all 461 retained coding assignments. | Core trustworthiness evidence | Controlled until consent check |
| excluded_scaffolding.csv | Preserves the 62 excluded conversational and logistical units. | Supporting audit | Controlled until consent check |
| semantic_exclusion_audit.csv | Documents the 42 final semantic exclusions and their previous assignments. | Core audit trail | Controlled until consent check |
| codebook_clean.csv | Defines the retained 71-entry open-code vocabulary and final coverage statistics. | Core analytical reference | Suitable for public release after final review |
| category_mapping_clean.csv | Connects instantiated codes to the eight principal requirement categories and participant coverage. | Core synthesis evidence | Suitable for public release after final review |
| response_level_coding_clean.csv | Aggregates coding to the 166 participant-by-topic response records. | Supporting analysis | Review before public release |
| question_mapping.csv | Links canonical topics to actual interviewer prompts within the submitted transcripts. | Supporting traceability | Controlled until consent check |
| questionnaire_topics_represented.csv | Lists only the 15 canonical guide topics represented in the final corpus. | Supporting scope record | Suitable for public release |
| quotation_traceability.csv | Preserves 35 selected exact participant-language phrases and their code mappings. | Supporting quotation evidence | Controlled until consent check |
| subgroup_category_analysis.csv | Reports descriptive category distributions by professional role and sector groupings. | Supporting analysis | Suitable for public release |
| sector_descriptive_differences.csv | Reports descriptive category-share differences between defence-related and private-sector records. | Supporting analysis | Suitable for public release |
| corpus_regularity_summary.csv | Reports the final lexical distinctness and same-topic similarity diagnostics. | Supporting methodological audit | Suitable for public release |
| coding_code_history.csv | Records the final 42 semantic-boundary removals from substantive coding. | Final-stage audit trail | Controlled until consent check |
| manuscript_claim_traceability.csv | Links the principal manuscript claims to controlling analytical, experimental, or standards evidence. | Core manuscript audit | Suitable for public release |
