pipeline {
    agent any

    environment {
        PYTHON_BIN = 'python3'
        VENV_DIR   = '.venv'
        APP_NAME   = 'mae-l1-provisioning-bot'
    }

    triggers {
        // Poll GitHub every 2 minutes (or replace with GitHub Webhook in Jenkins job settings)
        pollSCM('H/2 * * * *')
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build & Install Dependencies') {
            steps {
                sh '''
                    ${PYTHON_BIN} -m venv ${VENV_DIR}
                    . ${VENV_DIR}/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Syntax & Lint Check') {
            steps {
                sh '''
                    . ${VENV_DIR}/bin/activate
                    python -m py_compile bot.py src/*.py tests/*.py
                '''
            }
        }

        stage('Automated Unit Tests') {
            steps {
                sh '''
                    . ${VENV_DIR}/bin/activate
                    python -m unittest discover -s tests -p "test_*.py" -v
                '''
            }
        }

        stage('Container Build Verification') {
            when {
                expression {
                    return sh(script: 'command -v docker >/dev/null 2>&1', returnStatus: true) == 0
                }
            }
            steps {
                sh 'docker build -t ${APP_NAME}:build-${BUILD_NUMBER} .'
            }
        }
    }

    post {
        success {
            echo "Pipeline succeeded for ${APP_NAME} #${BUILD_NUMBER}"
            script {
                notifyWebex("SUCCESS", "Build #${env.BUILD_NUMBER} passed all syntax checks and unit tests.")
            }
        }
        failure {
            echo "Pipeline failed for ${APP_NAME} #${BUILD_NUMBER}"
            script {
                notifyWebex("FAILURE", "Build #${env.BUILD_NUMBER} FAILED. Check Jenkins Console Output.")
            }
        }
        always {
            cleanWs(cleanWhenNotBuilt: false, deleteDirs: true, patterns: [[pattern: '.venv', type: 'INCLUDE']])
        }
    }
}

def notifyWebex(String status, String details) {
    // Configure Jenkins Secret Text credentials 'webex-bot-token' and 'webex-room-id'
    // If not configured yet, skip gracefully so the build still completes cleanly.
    try {
        withCredentials([
            string(credentialsId: 'webex-bot-token', variable: 'WEBEX_TOKEN'),
            string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM')
        ]) {
            def payload = """{"roomId":"${WEBEX_ROOM}","markdown":"### Jenkins CI/CD — ${status}\\n- **Project:** Mae Team L1 Support Provisioning Bot\\n- **Details:** ${details}\\n- **Job:** ${env.JOB_NAME} (#${env.BUILD_NUMBER})"}"""
            sh """
                curl -sS -X POST https://webexapis.com/v1/messages \
                  -H "Authorization: Bearer ${WEBEX_TOKEN}" \
                  -H "Content-Type: application/json" \
                  -d '${payload}' >/dev/null
            """
        }
    } catch (Exception e) {
        echo "Webex notification skipped (configure 'webex-bot-token' and 'webex-room-id' credentials in Jenkins): ${e.message}"
    }
}
