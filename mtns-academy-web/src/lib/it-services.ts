export type ITService = {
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

export const itServices: ITService[] = [
  {
    slug: 'website-development',
    title: 'Website Development',
    shortTitle: 'Website Development',
    category: 'Web Solutions',
    summary: 'Professional, responsive websites that help businesses and organizations build a strong online presence.',
    description: 'We plan and develop modern websites for businesses, educational institutions, professionals and organizations. Each project is structured around its goals, audience, content and future growth.',
    idealFor: ['Business and corporate websites', 'Educational institution websites', 'Personal portfolios and professional profiles', 'Landing pages and campaign websites', 'Blogs and content-focused websites'],
    deliverables: ['Responsive page layouts', 'Content and navigation structure', 'Contact and inquiry sections', 'Search-friendly page foundations', 'Deployment-ready website'],
    technologies: ['Next.js', 'React', 'TypeScript', 'Tailwind CSS']
  },
  {
    slug: 'web-application-development',
    title: 'Web Application Development',
    shortTitle: 'Web Applications',
    category: 'Software Development',
    summary: 'Custom web applications that simplify daily operations, workflows and business management.',
    description: 'We design web-based systems around real operational requirements, with role-based access, dashboards, structured data and workflows that can grow with an organization.',
    idealFor: ['School and college management systems', 'Inventory and product management', 'HR and payroll workflows', 'CRM and customer management', 'Booking and management portals'],
    deliverables: ['Requirement-based application modules', 'User roles and permissions', 'Administrative dashboards', 'Database-backed workflows', 'Testing and deployment support'],
    technologies: ['React', 'Next.js', 'FastAPI', 'PostgreSQL']
  },
  {
    slug: 'ecommerce-development',
    title: 'E-commerce Development',
    shortTitle: 'E-commerce Solutions',
    category: 'Web Solutions',
    summary: 'Online stores with product catalogues, order workflows and payment integration options.',
    description: 'We build online shopping experiences that make it easier to present products, manage orders and serve customers. Payment, delivery and other integrations are planned according to the project requirements.',
    idealFor: ['Retail and fashion businesses', 'Online product stores', 'Small and medium businesses', 'Digital product sellers', 'Growing brands'],
    deliverables: ['Product catalogue and product pages', 'Cart and checkout workflow', 'Order management interface', 'Payment integration planning', 'Responsive storefront'],
    technologies: ['Next.js', 'React', 'REST APIs', 'PostgreSQL']
  },
  {
    slug: 'backend-api-development',
    title: 'Backend & API Development',
    shortTitle: 'Backend & APIs',
    category: 'Engineering',
    summary: 'Secure backend services, database design and API integrations for digital products.',
    description: 'We develop the server-side foundation behind websites and applications, including data models, authentication, business logic and integrations with external services.',
    idealFor: ['Web and mobile application teams', 'Businesses modernizing existing systems', 'Projects requiring custom APIs', 'Platforms with multiple user roles', 'Systems requiring third-party integrations'],
    deliverables: ['REST API design and implementation', 'Database schema and relationships', 'Authentication and authorization', 'Integration endpoints', 'API documentation and testing'],
    technologies: ['Python', 'FastAPI', 'PostgreSQL', 'Redis']
  },
  {
    slug: 'educational-software-lms',
    title: 'Educational Software & LMS',
    shortTitle: 'Educational Software',
    category: 'Education Technology',
    summary: 'Digital learning and academic management solutions for education providers.',
    description: 'We help education providers organize learning content, student activities and administrative workflows through purpose-built educational technology.',
    idealFor: ['Coaching centres and academies', 'Training institutes', 'Schools and colleges', 'Online course providers', 'Professional training organizations'],
    deliverables: ['Course and learning structures', 'Student and instructor workflows', 'Enrollment and progress features', 'Administrative management tools', 'Integration planning'],
    technologies: ['Next.js', 'React', 'FastAPI', 'PostgreSQL']
  },
  {
    slug: 'ui-ux-design',
    title: 'UI/UX Design',
    shortTitle: 'UI/UX Design',
    category: 'Design',
    summary: 'Clear, consistent and user-focused interfaces for websites, applications and dashboards.',
    description: 'We turn product requirements into understandable user journeys and interface designs, helping users complete tasks with less friction.',
    idealFor: ['New website and app concepts', 'Dashboard redesigns', 'Existing product improvements', 'Mobile-first experiences', 'Early-stage product prototypes'],
    deliverables: ['User flow planning', 'Wireframes and page structure', 'High-fidelity interface concepts', 'Reusable visual components', 'Developer handoff guidance'],
    technologies: ['Figma', 'Design Systems', 'Responsive UI', 'Accessibility Principles']
  },
  {
    slug: 'graphic-design-branding',
    title: 'Graphic Design & Branding',
    shortTitle: 'Graphic Design',
    category: 'Creative Services',
    summary: 'Visual identity and communication materials for businesses, professionals and organizations.',
    description: 'We create consistent visual materials that help organizations communicate their identity across digital and print channels.',
    idealFor: ['New businesses and startups', 'Educational organizations', 'Personal brands', 'Social media campaigns', 'Promotional activities'],
    deliverables: ['Logo and identity concepts', 'Social media creative designs', 'Business card layouts', 'Promotional graphics', 'Brand visual guidance'],
    technologies: ['Figma', 'Adobe Illustrator', 'Adobe Photoshop', 'Brand Guidelines']
  },
  {
    slug: 'hosting-deployment-maintenance',
    title: 'Hosting, Deployment & Maintenance',
    shortTitle: 'Hosting & Maintenance',
    category: 'Technical Operations',
    summary: 'Deployment assistance, website updates, backups and ongoing technical maintenance.',
    description: 'We help prepare applications for production and support their ongoing operation. Hosting and infrastructure choices depend on the needs, traffic and budget of each project.',
    idealFor: ['Newly developed websites', 'Existing business websites', 'Organizations without in-house IT support', 'Applications needing regular updates', 'Projects planning a deployment'],
    deliverables: ['Deployment planning', 'Domain and hosting setup assistance', 'Backup planning', 'Performance checks', 'Maintenance and update support'],
    technologies: ['Cloud Hosting', 'Docker', 'Linux', 'CI/CD']
  },
  {
    slug: 'it-support-security',
    title: 'IT Support & Security',
    shortTitle: 'IT Support & Security',
    category: 'Technical Operations',
    summary: 'Practical technical support, troubleshooting and security-focused maintenance.',
    description: 'We help identify and resolve common website and application issues and review basic security practices. The scope of every security engagement is agreed before work begins.',
    idealFor: ['Businesses with website issues', 'Organizations needing technical assistance', 'Existing application owners', 'Teams planning a security review', 'Websites requiring bug fixes'],
    deliverables: ['Issue assessment and troubleshooting', 'Bug fixing within agreed scope', 'Basic security configuration review', 'Dependency and update recommendations', 'Technical support documentation'],
    technologies: ['Application Security', 'Linux', 'Docker', 'Database Security']
  },
  {
    slug: 'seo-digital-solutions',
    title: 'SEO & Digital Solutions',
    shortTitle: 'SEO & Digital Solutions',
    category: 'Digital Growth',
    summary: 'Technical website improvements and measurement foundations for better online visibility.',
    description: 'We improve technical foundations that help search engines understand a website and help owners measure its performance. Rankings and traffic outcomes are not guaranteed.',
    idealFor: ['Business websites', 'Educational websites', 'Content publishers', 'Newly launched websites', 'Organizations improving site performance'],
    deliverables: ['Technical SEO review', 'Metadata and page structure recommendations', 'Performance improvement guidance', 'Analytics setup assistance', 'Search Console setup assistance'],
    technologies: ['Technical SEO', 'Google Analytics', 'Search Console', 'Web Performance']
  }
];

export function getITService(slug: string) {
  return itServices.find(service => service.slug === slug);
}

export const projectProcess = [
  { step: '01', title: 'Discover', description: 'We understand your goals, audience, requirements and constraints.' },
  { step: '02', title: 'Plan', description: 'We define the scope, proposed solution, timeline and estimated budget.' },
  { step: '03', title: 'Build', description: 'The agreed solution is designed, developed and reviewed in stages.' },
  { step: '04', title: 'Deliver', description: 'We test, hand over and discuss ongoing support where required.' }
];
