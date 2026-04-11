pipeline {
    agent any

    environment {
        IMAGE_NAME = 'storefront'
        IMAGE_TAG = "${BUILD_NUMBER}"
        APP_PORT = '8081'
        SECRET_KEY = 'my-super-secret-key'
        MANAGER_PASSWORD = 'admin123'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build and Deploy') {
            steps {
                sh '''
                docker compose down || true
                docker compose up -d --build
                '''
            }
        }

        stage('Verify') {
            steps {
                sh '''
                docker compose ps
                docker compose logs --tail=50
                '''
            }
        }
    }

    post {
        success {
            echo 'Deployment completed successfully.'
        }
        failure {
            echo 'Deployment failed. Check the compose logs above.'
        }
    }
}
