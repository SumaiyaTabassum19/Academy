export type RDService = {
  slug: string;
  title: string;
  shortTitle: string;
  category: string;
  summary: string;
  description: string;
  idealFor: string[];
  deliverables: string[];
  technologies: string[];
};

export const rdServices: RDService[] = [
  {
    slug: "research-consultation",
    title: "Research Consultation & Mentorship",
    shortTitle: "Research Consultation",
    category: "Research Design & Literature",
    summary: "One-to-one guidance to refine research ideas, objectives and project direction.",
    description: "Get structured academic and technical research guidance—from understanding a research problem to planning a realistic and achievable project.",
    idealFor: ["Undergraduate and postgraduate students", "Independent researchers", "University research teams", "Organizations exploring research"],
    deliverables: ["Research problem refinement", "Research objective development", "Research planning guidance", "Consultation summary and next-step plan"],
    technologies: ["Research Planning", "Academic Mentorship", "Research Design"]
  },
  {
    slug: "thesis-dissertation-guidance",
    title: "Thesis & Dissertation Guidance",
    shortTitle: "Thesis & Dissertation",
    category: "Thesis & Dissertation",
    summary: "Structured support throughout the thesis and dissertation research lifecycle.",
    description: "Guidance for topic selection, research planning, chapter structure, methodology, analysis interpretation, revision and preparation for academic review. The researcher retains authorship and responsibility for the submitted work.",
    idealFor: ["Undergraduate thesis students", "Master's dissertation students", "MPhil and PhD researchers", "Working professionals pursuing academic research"],
    deliverables: ["Topic and scope consultation", "Chapter-wise research plan", "Methodology and analysis guidance", "Revision checklist", "Viva preparation guidance"],
    technologies: ["Thesis Planning", "Academic Writing", "Research Methods"]
  },
  {
    slug: "research-proposal-synopsis",
    title: "Research Proposal & Synopsis Development",
    shortTitle: "Proposal & Synopsis",
    category: "Thesis & Dissertation",
    summary: "Develop a clear, coherent and researchable proposal or synopsis.",
    description: "Support for shaping a research proposal with a focused title, background, problem statement, research gap, objectives, questions, conceptual framework, methodology and references.",
    idealFor: ["Thesis and dissertation applicants", "MPhil and PhD researchers", "Grant and project applicants", "Academic research teams"],
    deliverables: ["Title refinement", "Problem statement and rationale", "Objectives and research questions", "Conceptual framework guidance", "Methodology outline"],
    technologies: ["Proposal Design", "Research Gap Analysis", "Academic Referencing"]
  },
  {
    slug: "literature-review",
    title: "Literature Review & Research Gap Analysis",
    shortTitle: "Literature Review",
    category: "Research Design & Literature",
    summary: "Organize academic sources, synthesize evidence and identify research gaps.",
    description: "Support for discovering relevant academic literature, organizing sources, comparing findings, synthesizing themes and developing a clear research-gap narrative.",
    idealFor: ["Thesis and dissertation researchers", "Research proposal authors", "Academic project teams", "Institutional research teams"],
    deliverables: ["Literature search strategy", "Organized source matrix", "Thematic synthesis framework", "Research-gap summary", "Reference organization guidance"],
    technologies: ["Academic Databases", "Reference Management", "Thematic Synthesis"]
  },
  {
    slug: "systematic-literature-review",
    title: "Systematic Literature Review & Evidence Synthesis",
    shortTitle: "Systematic Review",
    category: "Research Design & Literature",
    summary: "Plan and document a transparent, reproducible literature review process.",
    description: "Methodological support for systematic, scoping and other structured reviews, including review questions, protocol planning, search strategies, screening criteria and evidence synthesis. PRISMA 2020 guidance can be incorporated where appropriate.",
    idealFor: ["Postgraduate and doctoral researchers", "Review paper authors", "Academic research groups", "Evidence synthesis projects"],
    deliverables: ["Review question and protocol guidance", "Database search strategy", "Inclusion and exclusion criteria", "Screening workflow", "PRISMA flow diagram guidance", "Evidence extraction and synthesis plan"],
    technologies: ["PRISMA 2020", "Systematic Review Methods", "Reference Management"]
  },
  {
    slug: "research-methodology",
    title: "Research Methodology & Study Design",
    shortTitle: "Research Methodology",
    category: "Research Design & Literature",
    summary: "Choose suitable research methods aligned with your questions and objectives.",
    description: "Develop a defensible research design with appropriate qualitative, quantitative or mixed-method approaches, sampling, instruments, data collection and analysis strategies.",
    idealFor: ["Thesis and dissertation projects", "Academic researchers", "Institutional studies", "Applied research teams"],
    deliverables: ["Research design outline", "Method selection rationale", "Sampling strategy", "Data collection plan", "Methodology documentation guidance"],
    technologies: ["Qualitative Methods", "Quantitative Methods", "Mixed Methods"]
  },
  {
    slug: "questionnaire-research-instrument",
    title: "Questionnaire & Research Instrument Design",
    shortTitle: "Questionnaire Design",
    category: "Research Design & Literature",
    summary: "Design clear research instruments aligned with study objectives.",
    description: "Guidance for questionnaire structure, variable mapping, measurement scales, question wording and pilot-testing considerations.",
    idealFor: ["Survey-based thesis researchers", "Social science researchers", "Business research teams", "Institutional studies"],
    deliverables: ["Variable and construct mapping", "Questionnaire structure", "Measurement scale guidance", "Pilot-testing checklist", "Instrument review feedback"],
    technologies: ["Survey Design", "Measurement Scales", "Research Instruments"]
  },
  {
    slug: "data-analysis",
    title: "Research Data Analysis & Interpretation",
    shortTitle: "Data Analysis",
    category: "Data & Analytics",
    summary: "Responsible data preparation, statistical analysis and interpretation.",
    description: "Support for cleaning and exploring supplied research data, selecting appropriate statistical methods, presenting results and interpreting findings in relation to research questions.",
    idealFor: ["Academic researchers", "Survey-based studies", "Institutional research", "Business research teams"],
    deliverables: ["Data quality and cleaning report", "Descriptive and inferential analysis", "Tables and visualizations", "Results interpretation guidance", "Analysis documentation"],
    technologies: ["SPSS", "R", "Python", "Statistical Analysis"]
  },
  {
    slug: "qualitative-data-analysis",
    title: "Qualitative Data Coding & Analysis",
    shortTitle: "Qualitative Analysis",
    category: "Data & Analytics",
    summary: "Organize qualitative evidence through coding and structured interpretation.",
    description: "Methodological support for interview, focus group and textual datasets through coding frameworks, theme development and transparent qualitative interpretation.",
    idealFor: ["Interview-based researchers", "Social science students", "Education researchers", "Qualitative research teams"],
    deliverables: ["Coding framework guidance", "Codebook structure", "Theme development", "Evidence organization", "Findings presentation guidance"],
    technologies: ["Thematic Analysis", "Content Analysis", "Qualitative Methods"]
  },
  {
    slug: "data-collection-processing",
    title: "Data Collection Planning & Processing",
    shortTitle: "Data Processing",
    category: "Data & Analytics",
    summary: "Plan reliable data collection and prepare datasets for analysis.",
    description: "Support for data collection workflows, data dictionaries, validation rules, cleaning procedures and reproducible dataset preparation.",
    idealFor: ["Survey researchers", "Institutional studies", "Applied research projects", "Research teams working with existing datasets"],
    deliverables: ["Data collection workflow", "Data dictionary", "Validation and cleaning rules", "Prepared dataset structure", "Data quality notes"],
    technologies: ["Data Cleaning", "Data Validation", "Python", "Spreadsheet Workflows"]
  },
  {
    slug: "ai-ml-research-development",
    title: "AI & Machine Learning Research",
    shortTitle: "AI & ML Research",
    category: "Technology R&D",
    summary: "Applied AI and machine learning experimentation, prototyping and evaluation.",
    description: "Explore research problems through data assessment, baseline experiments, model development, evaluation and transparent technical reporting.",
    idealFor: ["Academic AI research", "Technology startups", "Applied research teams", "Organizations exploring intelligent systems"],
    deliverables: ["Problem and feasibility assessment", "Dataset assessment", "Experimental prototype", "Model evaluation report", "Technical documentation"],
    technologies: ["Python", "Machine Learning", "Deep Learning", "Model Evaluation"]
  },
  {
    slug: "software-research-development",
    title: "Software Research & Development",
    shortTitle: "Software R&D",
    category: "Technology R&D",
    summary: "Research-driven software prototypes and technical proof-of-concept development.",
    description: "Investigate technical approaches and build prototypes to validate software concepts, workflows, system architectures and application ideas.",
    idealFor: ["University project teams", "Technology startups", "Innovation teams", "Organizations testing software concepts"],
    deliverables: ["Technical feasibility review", "System architecture proposal", "Proof of concept", "Prototype evaluation", "Technical documentation"],
    technologies: ["Python", "FastAPI", "React", "PostgreSQL"]
  },
  {
    slug: "technical-paper-development",
    title: "Technical & Engineering Research Support",
    shortTitle: "Technical Research",
    category: "Technology R&D",
    summary: "Research and documentation support for technical and engineering projects.",
    description: "Support for structuring technical problems, reviewing relevant methods, documenting algorithms and system designs, and presenting experiments and results.",
    idealFor: ["Computer science researchers", "Engineering students", "Technical paper authors", "Applied technology teams"],
    deliverables: ["Technical problem definition", "Method and algorithm documentation", "Experiment planning", "Results presentation guidance", "Technical report structure"],
    technologies: ["Algorithms", "Software Engineering", "Experimental Evaluation"]
  },
  {
    slug: "product-innovation",
    title: "Product Innovation & Prototyping",
    shortTitle: "Product Innovation",
    category: "Technology R&D",
    summary: "Evaluate new ideas and turn promising concepts into testable prototypes.",
    description: "Explore user needs, product requirements and technical options before validating concepts through early prototypes and proof-of-concept development.",
    idealFor: ["Entrepreneurs and startups", "Business innovation teams", "Product owners", "Institutional innovation projects"],
    deliverables: ["Concept assessment", "Requirements outline", "Prototype or proof of concept", "Product development recommendations"],
    technologies: ["Product Discovery", "Prototyping", "UI/UX", "Software Engineering"]
  },
  {
    slug: "research-paper-manuscript",
    title: "Research Paper & Manuscript Development",
    shortTitle: "Research Manuscript",
    category: "Publication & Academic Quality",
    summary: "Improve the structure, clarity and presentation of research manuscripts.",
    description: "Guidance for developing research papers from completed studies, including manuscript structure, title, abstract, keywords, methods presentation, results organization and discussion.",
    idealFor: ["Thesis researchers preparing papers", "Early-career researchers", "Academic project teams", "Conference paper authors"],
    deliverables: ["Manuscript structure review", "Title and abstract feedback", "Section organization", "Tables and figure presentation guidance", "Author revision checklist"],
    technologies: ["Academic Writing", "Research Communication", "Citation Management"]
  },
  {
    slug: "journal-publication-support",
    title: "Journal & Conference Publication Support",
    shortTitle: "Publication Support",
    category: "Publication & Academic Quality",
    summary: "Prepare research outputs for a suitable journal or conference submission.",
    description: "Guidance on identifying relevant publication venues, understanding author guidelines, preparing submission materials and responding constructively to reviewer feedback. Publication or acceptance is never guaranteed.",
    idealFor: ["Research paper authors", "Postgraduate researchers", "Faculty and research teams", "Conference contributors"],
    deliverables: ["Journal and conference scope review", "Author guideline checklist", "Submission readiness review", "Cover letter guidance", "Reviewer response structure"],
    technologies: ["Publication Ethics", "Journal Selection", "Academic Communication"]
  },
  {
    slug: "academic-editing-proofreading",
    title: "Academic Editing, Proofreading & Formatting",
    shortTitle: "Editing & Formatting",
    category: "Publication & Academic Quality",
    summary: "Improve academic clarity, consistency, language and document presentation.",
    description: "Editing and proofreading support for grammar, readability, structure, formatting, citations, references, tables and figures while preserving the author's meaning and contribution.",
    idealFor: ["Thesis and dissertation authors", "Research paper authors", "Academic professionals", "Students preparing final submissions"],
    deliverables: ["Language and clarity review", "Consistency and formatting checks", "Citation and reference checks", "Table and figure presentation review", "Correction checklist"],
    technologies: ["Academic Style Guides", "APA", "IEEE", "Document Formatting"]
  },
  {
    slug: "thesis-correction-viva",
    title: "Thesis Correction & Viva Preparation",
    shortTitle: "Correction & Viva",
    category: "Thesis & Dissertation",
    summary: "Prepare revisions and communicate research confidently during a viva.",
    description: "Support for organizing supervisor or examiner feedback, planning corrections, improving presentation structure and preparing to explain research decisions and limitations.",
    idealFor: ["Thesis and dissertation candidates", "Master's students", "MPhil and PhD researchers", "Researchers preparing for final review"],
    deliverables: ["Correction matrix", "Revision prioritization", "Response-to-comments guidance", "Viva presentation outline", "Practice question framework"],
    technologies: ["Academic Presentation", "Research Communication", "Revision Planning"]
  },
  {
    slug: "feasibility-study",
    title: "Technical Feasibility & Research Study",
    shortTitle: "Feasibility Study",
    category: "Technology R&D",
    summary: "Assess technical feasibility, constraints, risks and implementation options.",
    description: "Evidence-based assessment of proposed research or technology initiatives in terms of requirements, resources, technical options, risks and practical implementation.",
    idealFor: ["Businesses evaluating new systems", "Institutional project owners", "Startup founders", "Research and development teams"],
    deliverables: ["Requirement assessment", "Technical options analysis", "Risk and constraint review", "Feasibility report"],
    technologies: ["Technical Research", "System Analysis", "Risk Assessment"]
  }
];

export function getRDService(slug: string) {
  return rdServices.find(service => service.slug === slug);
}

export const rdProjectProcess = [
  { step: "01", title: "Share your idea", description: "Tell us about your research topic, objectives, current progress and support requirements." },
  { step: "02", title: "Scope review", description: "We review the requirements, feasibility, expected outputs and the most suitable support approach." },
  { step: "03", title: "Proposal & quotation", description: "You receive a project scope, deliverables, estimated timeline and quotation for review." },
  { step: "04", title: "Collaborate & deliver", description: "After approval and agreed terms, work proceeds through planned stages with clear communication." }
];

export const rdServiceCategories = [
  {
    title: "Thesis & Dissertation",
    description: "Guidance from topic selection and proposal planning through revision and viva preparation."
  },
  {
    title: "Research Design & Literature",
    description: "Research questions, methodology, literature synthesis and systematic review planning."
  },
  {
    title: "Data & Analytics",
    description: "Research instruments, data preparation, statistical analysis and qualitative interpretation."
  },
  {
    title: "Publication & Academic Quality",
    description: "Manuscript development, publication readiness, editing, proofreading and formatting."
  },
  {
    title: "Technology R&D",
    description: "AI/ML, software prototypes, technical research, product innovation and feasibility studies."
  }
];