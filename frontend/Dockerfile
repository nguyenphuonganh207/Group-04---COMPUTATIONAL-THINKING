FROM node:20-alpine

WORKDIR /app

# Install frontend dependencies cleanly using lockfile cache
COPY package.json package-lock.json ./
RUN npm ci

# Copy React + Vite application source
COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
