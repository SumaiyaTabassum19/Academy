FROM node:24-alpine AS base
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./

FROM base AS deps
RUN npm ci

# ==========================================
# DEVELOPMENT (next dev, hot reload)
# ==========================================
# Runs as the image's `node` user (uid 1000) so the .next cache and anything
# else written through the bind mount stays owned by the host user.
FROM node:24-alpine AS development
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
RUN chown node:node /app
USER node
# Pre-create .next so the named cache volume mounted there inherits node's
# ownership instead of being created root-owned by the daemon.
RUN mkdir -p /app/.next
COPY --chown=node:node package.json package-lock.json ./
RUN npm ci
COPY --chown=node:node . .
EXPOSE 3000
CMD ["npm", "run", "dev", "--", "--hostname", "0.0.0.0", "--port", "3000"]

# ==========================================
# BUILD
# ==========================================
FROM deps AS builder
ARG API_BASE_URL=http://localhost:8000/api/v1
ARG NEXT_PUBLIC_SITE_URL=http://localhost:3000
ARG NEXT_PUBLIC_SITE_NAME="MTNS Academy"
ENV API_BASE_URL=$API_BASE_URL \
    NEXT_PUBLIC_SITE_URL=$NEXT_PUBLIC_SITE_URL \
    NEXT_PUBLIC_SITE_NAME=$NEXT_PUBLIC_SITE_NAME
COPY . .
RUN npm run build

# ==========================================
# PRODUCTION (next start)
# ==========================================
FROM base AS production
ENV NODE_ENV=production
RUN npm ci --omit=dev
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/next.config.ts ./
USER node
EXPOSE 3000
CMD ["npm", "run", "start", "--", "--hostname", "0.0.0.0", "--port", "3000"]
