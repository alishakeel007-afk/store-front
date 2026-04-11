pipeline {
    agent any

    environment {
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
                /usr/bin/docker compose down || true
                /usr/bin/docker compose up -d
                '''
            }
        }

        stage('Verify') {
            steps {
                sh '''
                /usr/bin/docker compose ps
                /usr/bin/docker compose logs --tail=50
                '''
            }
        }
    }

    post {
        success {
            echo 'Deployment completed successfully.'
        }
        failure {
            echo 'Deployment failed. Check logs.'
        }
    }
}
