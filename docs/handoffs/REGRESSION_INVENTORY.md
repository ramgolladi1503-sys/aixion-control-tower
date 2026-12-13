# Main regression inventory for B00-REG

These files are absent at donor 5428d13. Equivalent behavior may exist under other names. Compare assertions and fixtures. Report each ID in a new evidence record.

## [TowerSectionHeaderTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/androidTest/java/com/aixion/controltower/core/ui/TowerSectionHeaderTest.kt)

- R01 · `sectionTitleIsExposedAsHeadingAndSubtitleRemainsReadableContent`

## [ApprovalCardSummarySurfaceTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/androidTest/java/com/aixion/controltower/core/ui/components/ApprovalCardSummarySurfaceTest.kt)

- R02 · `requestSummaryUsesExistingSubtleSurfaceToken`

## [ApprovalDecisionActionAccessibilityTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/androidTest/java/com/aixion/controltower/feature/approvals/ApprovalDecisionActionAccessibilityTest.kt)

- R03 · `decisionActionsAnnounceRequestAndRiskWithoutChangingVisibleLabels`

## [AuthFormViewportWidthTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/androidTest/java/com/aixion/controltower/feature/auth/AuthFormViewportWidthTest.kt)

- R04 · `signInFormIsCenteredAndCappedOnWideViewport`

## [ApprovalNavigationBadgeTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/test/java/com/aixion/controltower/ApprovalNavigationBadgeTest.kt)

- R05 · `badgeCountUsesOnlyCurrentActionableApprovals`
- R06 · `badgeCountFailsClosedWhileSnapshotIsUnverified`

## [ControlTowerBackBehaviorTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/test/java/com/aixion/controltower/ControlTowerBackBehaviorTest.kt)

- R07 · `homeBackPromptsOnlyForAnActiveVerifiedSessionWhenDialogIsClosed`
- R08 · `backDoesNotReopenLogoutDialogOrInterceptOtherRoutes`

## [AgentAccessRepositoryTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/test/java/com/aixion/controltower/data/repository/AgentAccessRepositoryTest.kt)

- R09 · `createProjectTrimsNameAndDescriptionAndUsesDefaultStrictMode`
- R10 · `createProjectRejectsBlankNameBeforeRequest`

## [ApprovalExpiryCountdownTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/test/java/com/aixion/controltower/feature/approvals/ApprovalExpiryCountdownTest.kt)

- R11 · `countdownUsesReadableMinuteAndHourUnits`
- R12 · `countdownCallsOutImmediateAndPastExpiry`
- R13 · `countdownDoesNotHideMissingOrInvalidExpiry`

## [ApprovalExpiryFormattingTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/test/java/com/aixion/controltower/feature/approvals/ApprovalExpiryFormattingTest.kt)

- R14 · `formatsValidExpiryAsLocalizedAbsoluteTimeInRequestedZone`
- R15 · `missingAndUnparseableExpiryRemainExplicit`
- R16 · `expiryFormattingShowsAnAbsoluteCalendarDate`

## [AuthScreenPresentationTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/test/java/com/aixion/controltower/feature/auth/AuthScreenPresentationTest.kt)

- R17 · `accountIdentityRemovesRepeatedPartsAndPreservesTheDistinctRole`
- R18 · `onlyKnownAuthFailuresAreAssertiveErrors`

## [HomeHeroStatusStyleTest.kt](https://github.com/ramgolladi1503-sys/aixion-control-tower/blob/9a22281bac36876e4cb971e24e6a769502bd3a4f/mobile/android/app/src/test/java/com/aixion/controltower/feature/home/HomeHeroStatusStyleTest.kt)

- R19 · `freshEmptyQueueUsesNeutralColor`
- R20 · `unknownOrRefreshingApprovalStateUsesCautionColor`
- R21 · `pendingAndUnsupportedRequestsKeepTheirSemanticColors`
- R22 · `backendFailureUsesDangerColor`
