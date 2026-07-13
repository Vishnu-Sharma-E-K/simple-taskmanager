pipeline {
    agent any

    options {
        buildDiscarder(logRotator(
            numToKeepStr: '10',
            daysToKeepStr: '7'
        ))
        timeout(time: 15, unit: 'MINUTES')
    }

    environment {
        APP_NAME              = 'simple-taskmanager'
        APP_IMAGE             = 'simple-taskmanager'
        APP_PORT              = '5000'
        APP_URL = 'http://172.17.0.1:31333/health'
        SLO_AVAILABILITY      = '99'
        SLO_LATENCY_MS        = '500'
        ERROR_BUDGET_TOTAL    = '432'
        ERROR_BUDGET_USED     = '50'
        ERROR_BUDGET_THRESHOLD = '80'
    }

    stages {

        stage('Error Budget Check') {
            steps {
                script {
                    echo "============================================"
                    echo "         ERROR BUDGET CHECK                 "
                    echo "============================================"
                    def budgetUsedPercent = (env.ERROR_BUDGET_USED.toInteger() * 100) / env.ERROR_BUDGET_TOTAL.toInteger()
                    echo "Error Budget Total   : ${env.ERROR_BUDGET_TOTAL} mins/month"
                    echo "Error Budget Used    : ${env.ERROR_BUDGET_USED} mins"
                    echo "Error Budget Used %  : ${budgetUsedPercent}%"
                    echo "Deploy Threshold     : ${env.ERROR_BUDGET_THRESHOLD}%"
                    if (budgetUsedPercent >= env.ERROR_BUDGET_THRESHOLD.toInteger()) {
                        error "❌ DEPLOYMENT BLOCKED! Error Budget ${budgetUsedPercent}% consumed!"
                    } else {
                        echo "✅ Error Budget healthy! Proceeding!"
                    }
                }
            }
        }

        stage('Checkout') {
            steps {
                echo "============================================"
                echo "         CHECKOUT FROM GITHUB               "
                echo "============================================"
                git branch: 'main',
                    url: 'https://github.com/Vishnu-Sharma-E-K/simple-taskmanager.git'
                echo "✅ Code checked out successfully!"
            }
        }

        stage('Docker Build') {
            steps {
                script {
                    echo "============================================"
                    echo "         BUILDING DOCKER IMAGE              "
                    echo "============================================"
                    sh "docker build -t ${env.APP_IMAGE}:latest ."
                    sh "docker tag ${env.APP_IMAGE}:latest ${env.APP_IMAGE}:previous || true"
                    echo "✅ Docker image built successfully!"
                }
            }
        }

        stage('Import Image to k3s') {
            steps {
                script {
                    echo "============================================"
                    echo "      IMPORTING IMAGE TO K3S                "
                    echo "============================================"
                    sh "docker save ${env.APP_IMAGE}:latest -o /tmp/${env.APP_IMAGE}.tar"
                    sh "sudo k3s ctr images import /tmp/${env.APP_IMAGE}.tar"
                    echo "✅ Image imported to k3s!"
                }
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                script {
                    echo "============================================"
                    echo "      DEPLOYING TO KUBERNETES               "
                    echo "============================================"
                    sh "sudo kubectl apply -f k8s/deployment.yaml"
                    sh "sudo kubectl apply -f k8s/service.yaml"
                    sh "sudo kubectl rollout restart deployment/${env.APP_NAME}"
                    sh "sudo kubectl rollout status deployment/${env.APP_NAME} --timeout=60s"
                    echo "✅ Deployed to Kubernetes!"
                }
            }
        }

        stage('Post-Deployment SLI Measurement') {
            steps {
                script {
                    echo "============================================"
                    echo "     POST-DEPLOYMENT SLI MEASUREMENT        "
                    echo "============================================"
                    sleep(time: 15, unit: 'SECONDS')
                    def totalRequests  = 10
                    def successCount   = 0
                    def latencyMs = (Float.parseFloat(latency) * 1000).toInteger()
                    for (int i = 1; i <= totalRequests; i++) {
                        def httpCode = sh(
                            script: "curl -o /dev/null -s -w '%{http_code}' --max-time 5 ${env.APP_URL} || echo '000'",
                            returnStdout: true
                        ).trim()
                        def latency = sh(
                            script: "curl -o /dev/null -s -w '%{time_total}' --max-time 5 ${env.APP_URL} || echo '999'",
                            returnStdout: true
                        ).trim()
                        def latencyMs = (int)(Float.parseFloat(latency) * 1000)
                        totalLatencyMs += latencyMs
                        if (httpCode == '200') {                            successCount++
                            echo "Request ${i}: ✅ ${httpCode} — ${latencyMs}ms"
                        } else {
                            echo "Request ${i}: ❌ ${httpCode} — ${latencyMs}ms"
                        }
                    }
                    def availabilitySLI = (successCount * 100) / totalRequests
                    def avgLatencyMs    = (totalLatencyMs / totalRequests).toFloat().toInteger()
                    echo "============================================"
                    echo "Availability SLI : ${availabilitySLI}%"
                    echo "Avg Latency SLI  : ${avgLatencyMs}ms"
                    echo "SLO Availability : ${env.SLO_AVAILABILITY}%"
                    echo "SLO Latency      : ${env.SLO_LATENCY_MS}ms"
                    echo "============================================"
                    env.AVAILABILITY_SLI = availabilitySLI.toString()
                    env.AVG_LATENCY_MS   = avgLatencyMs.toString()
                }
            }
        }

        stage('SLO Validation') {
            steps {
                script {
                    echo "============================================"
                    echo "           SLO VALIDATION                   "
                    echo "============================================"
                    def availabilitySLI    = env.AVAILABILITY_SLI.toInteger()
                    def avgLatencyMs       = env.AVG_LATENCY_MS.toInteger()
                    def sloAvailability    = env.SLO_AVAILABILITY.toInteger()
                    def sloLatencyMs       = env.SLO_LATENCY_MS.toInteger()
                    def availabilityPassed = availabilitySLI >= sloAvailability
                    def latencyPassed      = avgLatencyMs <= sloLatencyMs
                    echo "Availability : ${availabilitySLI}% | SLO : ${sloAvailability}% | ${availabilityPassed ? '✅ PASS' : '❌ FAIL'}"
                    echo "Latency      : ${avgLatencyMs}ms  | SLO : ${sloLatencyMs}ms  | ${latencyPassed ? '✅ PASS' : '❌ FAIL'}"
                    if (!availabilityPassed || !latencyPassed) {
                        error "❌ SLO breach! Rolling back..."
                    } else {
                        echo "✅ All SLOs passed! Deployment successful!"
                    }
                }
            }
        }

    }

    post {
        success {
            echo """
            ============================================
                  ✅ DEPLOYMENT SUCCESSFUL
            ============================================
            App         : ${env.APP_NAME}
            Availability: ${env.AVAILABILITY_SLI}%
            Avg Latency : ${env.AVG_LATENCY_MS}ms
            SLO Status  : ✅ All passed
            ============================================
            """
        }
        failure {
            script {
                echo "❌ DEPLOYMENT FAILED — ROLLING BACK..."
                sh "sudo kubectl rollout undo deployment/${env.APP_NAME} || true"
                echo "✅ Rollback complete! Run RCA before next deployment!"
            }
        }
        always {
            echo """
            ============================================
            Build : ${env.BUILD_NUMBER} | ${currentBuild.currentResult}
            Error Budget: ${env.ERROR_BUDGET_USED}/${env.ERROR_BUDGET_TOTAL} mins
            ============================================
            """
        }
    }
}
