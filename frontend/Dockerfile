# Multi-stage build

# Stage 1: Development
FROM node:18-alpine as development
WORKDIR /app
COPY package*.json ./
RUN npm install
EXPOSE 5173
CMD ["npm", "run", "dev"]

# Stage 2: Builder
FROM node:18-alpine as builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build

# Stage 3: Production (Nginx)
FROM nginx:alpine as production
COPY --from=builder /app/dist /usr/share/nginx/html
COPY ngnix.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]