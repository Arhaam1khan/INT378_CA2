pipeline {
  agent { label 'hybridops-linux' } // Configure this label on the trusted Linux build/deploy agent.
  options { timestamps(); disableConcurrentBuilds(); timeout(time: 60, unit: 'MINUTES') }
  parameters {
    string(name: 'REPOSITORY_URL', defaultValue: 'https://github.com/Arhaam1khan/portfolio.git', description: 'Only the allowlisted HTTPS portfolio repository is accepted')
    string(name: 'GIT_REF', defaultValue: 'main', description: 'Branch or tag to build')
    booleanParam(name: 'PUBLISH_IMAGE', defaultValue: false, description: 'Push the image to Docker Hub using Jenkins Credentials')
    string(name: 'REGISTRY_IMAGE', defaultValue: 'docker.io/CHANGE_ME/hybridops-portfolio', description: 'Docker Hub image repository')
    choice(name: 'DEPLOY_TARGET', choices: ['local', 'none'], description: 'The pipeline supports local deployment; AWS remains a separately approved workflow')
    booleanParam(name: 'USE_GITHUB_CREDENTIALS', defaultValue: false, description: 'Bind github-token for authenticated checkout; anonymous public checkout is the default')
    booleanParam(name: 'USE_APPLICATION_SECRET', defaultValue: false, description: 'Mount application-secret-file at /run/secrets/application-secret for runtime only')
  }
  environment {
    IMAGE_NAME = 'hybridops-portfolio'
    IMAGE_TAG = "${BUILD_NUMBER}"
    BUILD_REPORTS = 'reports'
  }
  stages {
    stage('Platform Checkout') {
      steps { checkout scm }
    }
    stage('Platform Unit Tests') {
      steps {
        sh '''
          mkdir -p "$BUILD_REPORTS"
          python3 --version
          python3 -m py_compile scale_controller.py
          if python3 -m unittest discover -s tests -v > "$BUILD_REPORTS/platform-tests.txt" 2>&1; then
            cat "$BUILD_REPORTS/platform-tests.txt"
          else
            cat "$BUILD_REPORTS/platform-tests.txt"
            exit 1
          fi
        '''
      }
    }
    stage('Input Validation') {
      steps {
        withEnv([
          "REPOSITORY_URL=${params.REPOSITORY_URL}",
          "GIT_REF=${params.GIT_REF}",
          "PUBLISH_IMAGE=${params.PUBLISH_IMAGE}",
          "REGISTRY_IMAGE=${params.REGISTRY_IMAGE}"
        ]) {
          sh 'python3 -m hybridops.validation'
        }
      }
    }
    stage('Application Checkout') {
      steps {
        dir('app') {
          deleteDir()
          script {
            if (params.USE_GITHUB_CREDENTIALS) {
              checkout([$class: 'GitSCM', branches: [[name: params.GIT_REF]],
                userRemoteConfigs: [[url: params.REPOSITORY_URL, credentialsId: 'github-token']]])
            } else {
              git branch: params.GIT_REF, url: params.REPOSITORY_URL
            }
          }
        }
      }
    }
    stage('Dependency Installation and Application Tests') {
      steps {
        dir('app') {
          sh '''
            node --version
            npm --version
            npm ci
            if node -e "process.exit(require('./package.json').scripts?.test ? 0 : 1)"; then
              npm test
            else
              echo 'No application test script is declared; platform unit tests ran in the prior stage.'
            fi
          '''
        }
      }
    }
    stage('Linting') {
      steps { dir('app') { sh 'npm run lint' } }
    }
    stage('Dependency Vulnerability Audit') {
      steps {
        dir('app') {
          sh '''
            set +e
            npm audit --audit-level=high --json > ../reports/npm-audit.json
            status=$?
            set -e
            exit "$status"
          '''
        }
      }
    }
    stage('Trivy Filesystem Scan') {
      steps {
        sh '''
          set +e
          trivy fs --quiet --scanners vuln,secret,misconfig --severity HIGH,CRITICAL \
            --exit-code 0 --format json --output "$BUILD_REPORTS/trivy-filesystem.raw.json" app
          scan_status=$?
          if [ "$scan_status" -eq 0 ]; then
            python3 scripts/summarize-trivy-report.py "$BUILD_REPORTS/trivy-filesystem.raw.json" "$BUILD_REPORTS/trivy-filesystem-summary.json"
            scan_status=$?
          fi
          rm -f "$BUILD_REPORTS/trivy-filesystem.raw.json"
          exit "$scan_status"
        '''
      }
    }
    stage('Static Application Build') {
      steps { dir('app') { sh 'npm run build && test -f out/index.html' } }
    }
    stage('Docker Image Creation') {
      steps {
        sh 'cp Dockerfile.static app/Dockerfile && cp nginx.conf app/nginx.conf'
        dir('app') {
          sh '''
            docker build --pull --label org.opencontainers.image.source="$REPOSITORY_URL" \
              -t "$IMAGE_NAME:$IMAGE_TAG" -t "$IMAGE_NAME:build-$BUILD_NUMBER" .
          '''
        }
      }
    }
    stage('Trivy Image Scan') {
      steps {
        sh '''
          set +e
          trivy image --quiet --scanners vuln,secret,misconfig --severity HIGH,CRITICAL \
            --exit-code 0 --format json --output "$BUILD_REPORTS/trivy-image.raw.json" "$IMAGE_NAME:$IMAGE_TAG"
          scan_status=$?
          if [ "$scan_status" -eq 0 ]; then
            python3 scripts/summarize-trivy-report.py "$BUILD_REPORTS/trivy-image.raw.json" "$BUILD_REPORTS/trivy-image-summary.json"
            scan_status=$?
          fi
          rm -f "$BUILD_REPORTS/trivy-image.raw.json"
          exit "$scan_status"
        '''
      }
    }
    stage('Optional Docker Hub Publishing') {
      when { expression { return params.PUBLISH_IMAGE } }
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DOCKERHUB_USER', passwordVariable: 'DOCKERHUB_TOKEN')]) {
          sh '''
            set +x
            printf '%s' "$DOCKERHUB_TOKEN" | docker login --username "$DOCKERHUB_USER" --password-stdin
            docker tag "$IMAGE_NAME:$IMAGE_TAG" "$REGISTRY_IMAGE:$IMAGE_TAG"
            docker push "$REGISTRY_IMAGE:$IMAGE_TAG"
            docker logout
          '''
        }
      }
    }
    stage('Deployment') {
      when { expression { return params.DEPLOY_TARGET == 'local' } }
      steps {
        script {
          if (params.USE_APPLICATION_SECRET) {
            withCredentials([file(credentialsId: 'application-secret-file', variable: 'APP_SECRET_FILE')]) {
              sh 'bash scripts/deploy-static-container.sh "$IMAGE_NAME:$IMAGE_TAG" 3000'
            }
          } else {
            sh 'bash scripts/deploy-static-container.sh "$IMAGE_NAME:$IMAGE_TAG" 3000'
          }
        }
      }
    }
    stage('HTTP Health Verification') {
      when { expression { return params.DEPLOY_TARGET == 'local' } }
      steps { sh 'curl --fail --silent --show-error http://127.0.0.1:3000/ >/dev/null' }
    }
    stage('Deployment Summary and Reports') {
      steps {
        script {
          def deployment = params.DEPLOY_TARGET == 'local' ? 'local deployment passed HTTP health check' : 'deployment skipped by operator selection'
          writeFile file: "$BUILD_REPORTS/summary.txt", text: "Build ${env.BUILD_NUMBER}: ${env.IMAGE_NAME}:${env.IMAGE_TAG}; ${deployment}.\n"
          echo "Build ${env.BUILD_NUMBER} completed. Image tag: ${env.IMAGE_NAME}:${env.IMAGE_TAG}. Target: ${params.DEPLOY_TARGET}."
        }
        archiveArtifacts artifacts: 'reports/**', fingerprint: true, allowEmptyArchive: true
      }
    }
  }
  post {
    always {
      sh 'find reports -type f -name "*.raw.json" -delete 2>/dev/null || true'
      archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
      junit testResults: 'reports/junit/*.xml', allowEmptyResults: true
    }
    success { echo 'Build, test, lint, audit, security scanning, image build and selected delivery completed.' }
    failure { echo 'Pipeline failed. Candidate deployment rollback is handled by scripts/deploy-static-container.sh; inspect stage results before retrying.' }
  }
}
