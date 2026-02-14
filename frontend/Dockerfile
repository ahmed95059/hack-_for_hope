FROM node:20-alpine

WORKDIR /app
COPY package.json package-lock.json tsconfig.json vite.config.ts index.html /app/
COPY src /app/src
RUN npm ci

CMD ["npm", "run", "dev"]
