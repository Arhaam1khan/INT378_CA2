pipeline {
  agent { label 'hybridops-linux' }
  options { timestamps(); disableConcurrentBuilds(); timeout(time: 60, unit: 'MINUTES') }
  parameters {
    string(name: 'DEPLOYMENT_ID', defaultValue: '', description: 'Created by the private dashboard')
    string(name: 'REPOSITORY_URL', defaultValue: '', description: 'Public GitHub repository URL')
    string(name: 'GIT_REF', defaultValue: '', description: 'Optional branch; blank selects the GitHub default branch')
  }
  environment {
    AWS_ACCESS_KEY_ID = credentials('aws-access-key-id')
    AWS_SECRET_ACCESS_KEY = credentials('aws-secret-access-key')
    DASHBOARD_CALLBACK_TOKEN = credentials('dashboard-callback-token')
    CODEBUILD_BUILD_ID = ''
    IMAGE_URI = ''
    PUBLIC_APP_URL = ''
    DEPLOY_STARTED = 'false'
    DEPLOY_FINALIZED = 'false'
  }
  stages {
    stage('Validate submission') {
      steps {
        sh '''
          python3 -m hybridops.validation "$REPOSITORY_URL" "$GIT_REF" "$DEPLOYMENT_ID"
        '''
      }
    }
    stage('Prepare deployment') {
      steps {
        script {
          if (!params.GIT_REF?.trim()) {
            env.GIT_REF = sh(returnStdout: true, script: 'python3 scripts/default_branch.py "$REPOSITORY_URL"').trim()
            if (!env.GIT_REF) { error('Could not determine the repository default branch.') }
          }
          sh 'python3 -m hybridops.validation "$REPOSITORY_URL" "$GIT_REF" "$DEPLOYMENT_ID"'
        }
        sh 'python3 scripts/dashboard_update.py "$DEPLOYMENT_ID" stage="CodeBuild queued" branch="$GIT_REF" build="Running"'
      }
    }
    stage('Start isolated AWS CodeBuild') {
      steps {
        script {
          env.CODEBUILD_BUILD_ID = sh(returnStdout: true, script: '''
            python3 scripts/start-codebuild.py "$REPOSITORY_URL" "$GIT_REF" "$DEPLOYMENT_ID" "$AWS_DEFAULT_REGION" "$CODEBUILD_PROJECT"
          ''').trim()
          echo "Started isolated CodeBuild job ${env.CODEBUILD_BUILD_ID}"
        }
      }
    }
    stage('Application tests, security scans, image build and ECR push') {
      steps {
        sh 'python3 scripts/wait-codebuild.py "$CODEBUILD_BUILD_ID" "$AWS_DEFAULT_REGION"'
        sh 'aws s3 cp "s3://$REPORTS_BUCKET/reports/$DEPLOYMENT_ID.zip" reports/codebuild-reports.zip'
        sh 'mkdir -p reports/codebuild && unzip -oq reports/codebuild-reports.zip -d reports/codebuild'
        script {
          env.IMAGE_URI = "${env.ECR_REPOSITORY_URI}:${env.DEPLOYMENT_ID}"
          env.FRAMEWORK = readFile('reports/codebuild/framework.txt').trim()
          if (!(env.FRAMEWORK in ['static', 'node', 'next'])) { error('CodeBuild returned an unsupported application type.') }
          sh 'python3 scripts/dashboard_update.py "$DEPLOYMENT_ID" stage="Security passed; image pushed" framework="$FRAMEWORK" infrastructure="CodeBuild and ECR ready" build="Passed" security="Passed" image="Pushed to ECR"'
        }
      }
    }
    stage('Deploy to EC2 using Systems Manager') {
      steps {
        script {
          env.PUBLIC_APP_URL = sh(returnStdout: true, script: '''
            python3 scripts/deploy-aws.py "$EC2_INSTANCE_ID" "$IMAGE_URI" "$AWS_DEFAULT_REGION" deploy
          ''').trim()
          env.DEPLOY_STARTED = 'true'
          sh 'python3 scripts/dashboard_update.py "$DEPLOYMENT_ID" stage="Application deployed; checking health" infrastructure="EC2 connected through SSM" deployment="Deployed" url="$PUBLIC_APP_URL"'
        }
      }
    }
    stage('Verify public application health') {
      steps {
        sh 'curl --fail --silent --show-error --max-time 15 "$PUBLIC_APP_URL/" >/dev/null'
        sh 'python3 scripts/dashboard_update.py "$DEPLOYMENT_ID" stage="Health check passed" deployment="Healthy" url="$PUBLIC_APP_URL"'
      }
    }
    stage('Finalize healthy deployment') {
      steps {
        sh 'python3 scripts/deploy-aws.py "$EC2_INSTANCE_ID" "$IMAGE_URI" "$AWS_DEFAULT_REGION" finalize'
        script { env.DEPLOY_FINALIZED = 'true' }
      }
    }
  }
  post {
    success {
      sh 'python3 scripts/dashboard_update.py "$DEPLOYMENT_ID" stage="Deployment successful" status="Success" deployment="Healthy" url="$PUBLIC_APP_URL"'
    }
    failure {
      sh 'if [ "$DEPLOY_STARTED" = true ] && [ "$DEPLOY_FINALIZED" != true ]; then python3 scripts/deploy-aws.py "$EC2_INSTANCE_ID" "$IMAGE_URI" "$AWS_DEFAULT_REGION" rollback || true; fi'
      sh 'python3 scripts/dashboard_update.py "$DEPLOYMENT_ID" stage="Deployment failed" status="Failed" error="Pipeline failed. Review the Jenkins stage and archived security reports." || true'
    }
    always {
      sh '''
        mkdir -p reports/codebuild
        if [ -n "$CODEBUILD_BUILD_ID" ] && aws s3 cp "s3://$REPORTS_BUCKET/reports/$DEPLOYMENT_ID.zip" reports/codebuild-reports.zip >/dev/null 2>&1; then
          unzip -oq reports/codebuild-reports.zip -d reports/codebuild || true
        fi
      '''
      archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
    }
  }
}
