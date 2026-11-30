Feature: Deploy an approved GitHub portfolio repository
  Scenario: Successful static portfolio deployment
    Given the Jenkins job is configured with the HYBRIDOPS pipeline
    And the repository URL is https://github.com/Arhaam1khan/portfolio.git
    And the selected branch is main
    When the pipeline installs dependencies, runs lint and builds the static export
    And the container image is created and scanned
    And the container is started on the homelab
    Then an HTTP GET to the local application endpoint returns success

  Scenario: Reject an unapproved source repository
    Given a user supplies a repository outside the portfolio allowlist
    When the Jenkins pipeline validates the repository URL
    Then the pipeline stops before checking out or executing application code

  Scenario: Simulate scale-out after sustained load
    Given the controller is running in simulation mode
    And Prometheus reports physical RAM above 40 percent continuously for 30 seconds
    When the high-load window and cooldown have elapsed
    Then the controller emits a simulated overflow provisioning decision
    And it does not create AWS resources or modify traffic

  Scenario: Simulate scale-in after sustained low load
    Given the controller has entered the simulated hybrid-active state
    And Prometheus reports physical RAM below 30 percent continuously for 60 seconds
    When the low-load window and cooldown have elapsed
    Then the controller emits a simulated drain and removal decision
