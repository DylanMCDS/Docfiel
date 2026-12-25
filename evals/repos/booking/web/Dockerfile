FROM node:22-slim
WORKDIR /srv
COPY . .
RUN corepack enable && pnpm install && pnpm build
CMD ["pnpm", "dev", "--host"]
