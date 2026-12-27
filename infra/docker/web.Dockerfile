FROM node:24-bookworm-slim
WORKDIR /workspace
COPY package.json package-lock.json ./
COPY apps/web/package.json apps/web/
COPY packages/shared-types/package.json packages/shared-types/
RUN npm ci --no-audit --no-fund
COPY packages/shared-types packages/shared-types
COPY apps/web apps/web
EXPOSE 3000
CMD ["npm", "run", "dev:web"]
